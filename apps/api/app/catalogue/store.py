"""Single-snapshot reads for the small demo catalogue."""

import os
from functools import lru_cache
from typing import Any

import psycopg
from psycopg import sql
from pydantic import ValidationError

from .fixtures import fixtures
from .models import Catalogue


class Unavailable(Exception):
    pass


def seed(conn: psycopg.Connection[Any]) -> None:
    """Caller owns the transaction. Upsert fixture IDs only, in FK order."""
    data = fixtures()
    for name, records in data.model_dump().items():
        cols = [sql.Identifier(c) for c in records[0]]
        updates = [
            sql.SQL("{0}=excluded.{0}").format(c)
            for c in cols
            if c != sql.Identifier("id")
        ]
        query = sql.SQL(
            "insert into wte.{} ({}) values ({}) on conflict(id) do update set {}"
        ).format(
            sql.Identifier(name),
            sql.SQL(",").join(cols),
            sql.SQL(",").join(sql.Placeholder() for _ in cols),
            sql.SQL(",").join(updates),
        )
        with conn.cursor() as cursor:
            cursor.executemany(query, [tuple(record.values()) for record in records])


def snapshot(conn: psycopg.Connection[Any]) -> Catalogue:
    parts = [
        sql.SQL(
            "{},(select coalesce(jsonb_agg(t order by id),'[]'::jsonb) from wte.{} t)"
        ).format(sql.Literal(name), sql.Identifier(name))
        for name in Catalogue.model_fields
    ]
    row = conn.execute(
        sql.SQL("select jsonb_build_object({})::text").format(sql.SQL(",").join(parts))
    ).fetchone()
    if row is None:
        raise Unavailable
    return Catalogue.model_validate_json(row[0])


@lru_cache(maxsize=1)
def local() -> Catalogue:
    return fixtures()


def catalogue() -> Catalogue:
    try:
        mode = os.getenv("CATALOGUE_PROVIDER", "fixture")
        if mode == "fixture":
            return local()
        if mode != "postgres":
            raise Unavailable
        with psycopg.connect(
            os.environ["DATABASE_URL"], connect_timeout=4, prepare_threshold=None
        ) as conn:
            conn.execute("set transaction read only")
            conn.execute("set local statement_timeout='4s'")
            if conn.execute("select current_user").fetchone() != ("wte_reader",):
                raise Unavailable
            return snapshot(conn)
    except (KeyError, psycopg.Error, OSError, ValidationError) as exc:
        raise Unavailable from exc


if __name__ == "__main__":
    with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"]) as database:
        seed(database)
    print("Synthetic catalogue seeded.")
