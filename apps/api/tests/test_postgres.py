"""Run only on an empty throwaway PostgreSQL cluster. All changes roll back."""

import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from app.catalogue.fixtures import fixtures
from app.catalogue.store import seed, snapshot

root = Path(__file__).resolve().parents[3] / "supabase"


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires disposable cluster"
)
@pytest.mark.parametrize("supabase", [False, True])
def test_schema_and_roles(supabase: bool) -> None:
    with (
        psycopg.connect(os.environ["TEST_DATABASE_URL"]) as conn,
        conn.transaction(force_rollback=True),
    ):
        assert conn.execute(
            "select to_regnamespace('wte'),to_regnamespace('auth')"
        ).fetchone() == (None, None)
        if supabase:
            conn.execute(
                "create schema auth; create table auth.users(id uuid primary key)"
            )
        files = sorted((root / "migrations").glob("*.sql"))
        for file in files:
            conn.execute(file.read_text())
        seed(conn)
        data = fixtures()
        campus = data.campuses[0].id
        uid = uuid4()
        conn.execute(
            "insert into wte.users(id,campus_id,mode,diet) values(%s,%s,'demo','vegan'),(gen_random_uuid(),%s,'demo','vegetarian')",
            (uid, campus, campus),
        )
        seed(conn)
        assert conn.execute("select count(*) from wte.users").fetchone() == (2,)
        if supabase:
            with pytest.raises(psycopg.errors.ForeignKeyViolation), conn.transaction():
                conn.execute(
                    "insert into wte.users(campus_id,mode,diet,auth_subject) values(%s,'hosted','vegan',gen_random_uuid())",
                    (campus,),
                )
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute("update wte.dishes set price_paise=-1")
        with pytest.raises(psycopg.errors.ForeignKeyViolation), conn.transaction():
            conn.execute("update wte.dishes set restaurant_id=gen_random_uuid()")
        conn.execute("set local role wte_reader")
        actual = snapshot(conn)
        for field in data.model_fields_set:
            assert sorted(getattr(actual, field), key=lambda x: x.id) == sorted(
                getattr(data, field), key=lambda x: x.id
            )
        for statement in (
            "update wte.dishes set stock=1",
            "select * from wte.users",
            "select * from wte.orders",
            "select * from wte.group_sessions",
        ):
            with (
                pytest.raises(psycopg.errors.InsufficientPrivilege),
                conn.transaction(),
            ):
                conn.execute(statement)
        conn.execute("reset role")
        conn.execute(
            "update wte.restaurants set active=false where id=%s",
            (data.restaurants[0].id,),
        )
        conn.execute("update wte.dishes set stock=0 where id=%s", (data.dishes[-1].id,))
        conn.execute("set local role wte_reader")
        assert len(snapshot(conn).dishes) == 189
        conn.execute("reset role")
        conn.execute("set local role wte_student")
        assert conn.execute("select id from wte.users").fetchall() == []
        conn.execute("select set_config('wte.student_id',%s,true)", (str(uid),))
        assert conn.execute("select id from wte.users").fetchall() == [(uid,)]
        conn.execute("reset role")
        for name in ("group_sessions", "recommendations", "private", "catalogue"):
            conn.execute((root / "rollback" / (name + ".sql")).read_text())
        for file in files:
            conn.execute(file.read_text())
        seed(conn)
        assert len(snapshot(conn).dishes) == 200


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires disposable cluster"
)
def test_demo_group_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import UTC, datetime, timedelta
    from secrets import token_hex

    import fastapi
    from app.groups import store
    from app.groups.models import Member, Room
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    url = os.environ["TEST_DATABASE_URL"]
    password = token_hex(24)
    with psycopg.connect(url) as conn:
        assert conn.execute("select to_regnamespace('wte')").fetchone() == (None,)
        for file in sorted((root / "migrations").glob("*.sql")):
            conn.execute(file.read_text())
        conn.execute(
            sql.SQL("alter role wte_groups password {}").format(sql.Literal(password))
        )
    try:
        monkeypatch.setenv(
            "GROUP_DATABASE_URL",
            make_conninfo(url, user="wte_groups", password=password),
        )
        group = Room(
            campus_id=uuid4(),
            members=[Member(identity="test", name="Host")],
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
        store.create(group, "DEMO")
        first = store.lookup("DEMO", invite=True)
        other = store.lookup(str(group.id))
        store.save(first)
        assert store.lookup(str(group.id)).revision == 2
        with pytest.raises(fastapi.HTTPException) as err:
            store.save(other)
        assert err.value.status_code == 409
    finally:
        with psycopg.connect(url) as conn:
            for name in ("group_sessions", "recommendations", "private", "catalogue"):
                conn.execute((root / "rollback" / (name + ".sql")).read_text())
