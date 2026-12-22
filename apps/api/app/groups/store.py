"""Short-lived demo aggregates. Revision-checked writes also serialize joins."""

import hashlib
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from time import time

import psycopg
from fastapi import HTTPException

from .models import Room


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@contextmanager
def connection() -> Iterator[
    sqlite3.Connection | psycopg.Connection[tuple[object, ...]]
]:
    url = os.getenv("GROUP_DATABASE_URL")
    try:
        if url:
            with psycopg.connect(url, connect_timeout=4, prepare_threshold=None) as pg:
                if pg.execute("select current_user").fetchone() != ("wte_groups",):
                    raise HTTPException(503)
                pg.execute("set local search_path = pg_catalog,wte")
                pg.execute("set local statement_timeout='4s'")
                yield pg
        else:
            path = Path(
                os.getenv("GROUP_DB_PATH", Path.home() / ".whattoeat" / "groups.db")
            )
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            db = sqlite3.connect(path)
            try:
                with db:
                    db.execute(
                        "create table if not exists group_sessions(id text primary key,invite text unique not null, expires integer not null, revision integer not null,payload text not null)"
                    )
                    yield db
            finally:
                db.close()
    except (psycopg.Error, sqlite3.Error, OSError) as exc:
        raise HTTPException(503) from exc


def execute(sql: str, args: tuple[object, ...]) -> str | None:
    with connection() as db:
        if isinstance(db, sqlite3.Connection):
            row = db.execute(sql, args).fetchone()
        else:
            row = db.execute(sql.replace("?", "%s"), args).fetchone()
        return str(row[0]) if row else None


def lookup(key: str, *, invite: bool = False) -> Room:
    column = "invite" if invite else "id"
    payload = execute(
        f"select payload from group_sessions where {column}=? and expires>?",
        (digest(key.upper()) if invite else key, int(time())),
    )
    if payload is None:
        raise HTTPException(404)
    return Room.model_validate_json(payload)


def create(room: Room, code: str) -> None:
    execute("delete from group_sessions where expires<=? returning id", (int(time()),))
    execute(
        "insert into group_sessions(id,invite,expires,revision,payload) values(?,?,?,?,?) returning id",
        (
            str(room.id),
            digest(code),
            int(room.expires_at.timestamp()),
            room.revision,
            room.model_dump_json(),
        ),
    )


def save(room: Room) -> None:
    room.revision += 1
    if not execute(
        "update group_sessions set revision=?,payload=? where id=? and revision=? and expires>? returning id",
        (
            room.revision,
            room.model_dump_json(),
            str(room.id),
            room.revision - 1,
            int(time()),
        ),
    ):
        raise HTTPException(409)
