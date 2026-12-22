"""Email/password exchange and short-lived, revocable application sessions."""

import hashlib
import hmac
import os
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from time import time
from typing import Annotated
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, SecretStr

router = APIRouter(prefix="/v1/account", tags=["Accounts"])


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    path = Path(
        os.getenv("ACCOUNT_DB_PATH", Path.home() / ".whattoeat" / "accounts.db")
    )
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        db = sqlite3.connect(path)
        try:
            with db:
                db.executescript("""
                CREATE TABLE IF NOT EXISTS students(
                    subject TEXT PRIMARY KEY, salt BLOB, password BLOB,
                    version INTEGER NOT NULL DEFAULT 0, profile TEXT);
                CREATE TABLE IF NOT EXISTS sessions(
                    digest TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES students,
                    binding TEXT NOT NULL, expires INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS issued_quotes(
                    session_digest TEXT PRIMARY KEY REFERENCES sessions(digest) ON DELETE CASCADE,
                    version INTEGER NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS receipts(
                    id TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES students,
                    nonce TEXT NOT NULL, request TEXT NOT NULL, payload TEXT NOT NULL,
                    UNIQUE(subject,nonce));
                CREATE TABLE IF NOT EXISTS reporting_ids(
                    subject TEXT PRIMARY KEY REFERENCES students ON DELETE CASCADE,
                    actor TEXT UNIQUE NOT NULL);
                CREATE TABLE IF NOT EXISTS cart_links(
                    actor TEXT PRIMARY KEY REFERENCES reporting_ids(actor) ON DELETE CASCADE,
                    flow TEXT NOT NULL,dish TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS product_events(
                    campus TEXT NOT NULL,actor TEXT NOT NULL,kind TEXT NOT NULL,
                    flow TEXT NOT NULL,at INTEGER NOT NULL,value INTEGER, tag TEXT NOT NULL,
                    dedup TEXT NOT NULL, PRIMARY KEY(campus,actor,kind,dedup));
                CREATE INDEX IF NOT EXISTS events_time ON product_events(campus,at);
                PRAGMA foreign_keys=ON;
                BEGIN IMMEDIATE;
                """)
                yield db
        finally:
            db.close()
    except (OSError, sqlite3.Error) as e:
        raise HTTPException(503) from e


def api_key() -> str:
    return os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY", "")


def provider() -> str:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = api_key()
    if not url and not key:
        return ""
    if not key or not url.startswith("https://"):
        raise HTTPException(503)
    return url


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: SecretStr = Field(min_length=8, max_length=128)


def hosted(url: str, body: Credentials, register: bool) -> tuple[str, int] | None:
    endpoint = "signup" if register else "token?grant_type=password"
    try:
        with httpx.Client(
            base_url=url + "/auth/v1/",
            headers={"apikey": api_key()},
            timeout=6,
        ) as client:
            response = client.post(
                endpoint,
                json={
                    "email": body.email,
                    "password": body.password.get_secret_value(),
                },
            )
            if response.status_code == 429:
                raise HTTPException(429)
            if response.is_server_error:
                raise HTTPException(503)
            if not response.is_success:
                raise HTTPException(401)
            result = response.json()
            if register and "access_token" not in result:
                return None
            user = client.get(
                "user", headers={"Authorization": "Bearer " + result["access_token"]}
            )
            if not user.is_success:
                raise HTTPException(401)
            subject = str(UUID(user.json()["id"]))
            return url + "/" + subject, min(3600, int(result["expires_in"]))
    except (ValueError, TypeError, KeyError, httpx.HTTPError) as e:
        raise HTTPException(503) from e


class Access(BaseModel):
    token: str | None = None
    lifetime: int = 0


def purge(db: sqlite3.Connection) -> None:
    db.execute("DELETE FROM sessions WHERE expires<=?", (int(time()),))
    db.execute(
        "DELETE FROM receipts WHERE subject LIKE 'guest:%' AND subject NOT IN (SELECT subject FROM sessions)"
    )
    db.execute(
        "DELETE FROM students WHERE subject LIKE 'guest:%' AND subject NOT IN (SELECT subject FROM sessions)"
    )


def issue(db: sqlite3.Connection, subject: str, lifetime: int) -> Access:
    token = secrets.token_hex(32)
    db.execute(
        "INSERT INTO sessions VALUES (?,?,?,?)",
        (
            hashlib.sha256(token.encode()).hexdigest(),
            subject,
            str(uuid4()),
            int(time()) + lifetime,
        ),
    )
    purge(db)
    return Access(token=token, lifetime=lifetime)


def authenticate(body: Credentials, register: bool) -> Access:
    url = provider()
    if url:
        identity = hosted(url, body, register)
        if identity is None:
            return Access()
        subject, lifetime = identity
        with transaction() as db:
            db.execute("INSERT OR IGNORE INTO students(subject) VALUES (?)", (subject,))
            return issue(db, subject, lifetime)
    subject = "local:" + body.email.casefold()
    with transaction() as db:
        row = db.execute(
            "SELECT salt,password FROM students WHERE subject=?", (subject,)
        ).fetchone()
    salt = row[0] if row else secrets.token_bytes(16)
    password = hashlib.scrypt(
        body.password.get_secret_value().encode(),
        salt=salt,
        n=2**15,
        r=8,
        p=3,
        maxmem=64 * 1024**2,
    )
    with transaction() as db:
        if register:
            if not db.execute(
                "INSERT OR IGNORE INTO students(subject,salt,password) VALUES (?,?,?)",
                (subject, salt, password),
            ).rowcount:
                raise HTTPException(409)
        elif not row or not hmac.compare_digest(password, row[1]):
            raise HTTPException(401)
        return issue(db, subject, 86400)


@router.post("/login")
def login(body: Credentials) -> Access:
    return authenticate(body, False)


@router.post("/register")
def register(body: Credentials) -> Access:
    return authenticate(body, True)


@router.post("/demo")
def demo() -> Access:
    if provider():
        raise HTTPException(403)
    subject = "guest:" + str(uuid4())
    with transaction() as db:
        db.execute("INSERT INTO students(subject) VALUES (?)", (subject,))
        return issue(db, subject, 86400)


Auth = Annotated[str | None, Header(alias="Authorization")]
Binding = Annotated[UUID, Header(alias="X-Session")]


def digest(auth: str | None) -> str:
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(401)
    return hashlib.sha256(auth[7:].encode()).hexdigest()


def identity(
    db: sqlite3.Connection, auth: str | None, binding: UUID | None = None
) -> tuple[str, UUID]:
    row = db.execute(
        "SELECT subject,binding FROM sessions WHERE digest=? AND expires>?",
        (digest(auth), time()),
    ).fetchone()
    if not row or (binding and row[1] != str(binding)):
        raise HTTPException(401)
    url = provider()
    if not (
        row[0].startswith(url + "/") if url else row[0].startswith(("local:", "guest:"))
    ):
        raise HTTPException(401)
    return row[0], UUID(row[1])


@router.post("/logout")
def logout(authorization: Auth = None) -> None:
    with transaction() as db:
        db.execute("DELETE FROM sessions WHERE digest=?", (digest(authorization),))
        purge(db)
