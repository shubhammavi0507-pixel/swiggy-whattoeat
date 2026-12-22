"""Pseudonymous event ledger. Only request and display signals come from the client."""

import json
import os
import sqlite3
from time import time
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field

from ..catalogue.routes import Data, stores
from ..recommendations.models import Input
from .auth import Auth, Binding, identity, router, transaction

REQUEST = "recommendation_requested"
VIEW = "recommendation_viewed"
SELECT = "recommendation_selected"
ADD = "cart_item_added"
START = "checkout_started"
ORDER = "simulated_order_completed"
GROUP = "group_created"
SOLVE = "group_optimized"
RATE = "feedback_submitted"
MESS = "mess_chosen"
KINDS = (REQUEST, VIEW, SELECT, ADD, START, ORDER, GROUP, SOLVE, RATE, MESS)


def actor(db: sqlite3.Connection, subject: str) -> str:
    db.execute(
        "INSERT OR IGNORE INTO reporting_ids VALUES (?,?)", (subject, str(uuid4()))
    )
    return str(
        db.execute(
            "SELECT actor FROM reporting_ids WHERE subject=?", (subject,)
        ).fetchone()[0]
    )


def grants(key: str) -> set[str]:
    try:
        values = json.loads(os.getenv("ANALYTICS_GRANTS") or "{}").get(key, [])
        if isinstance(values, list):
            return {str(UUID(v)) for v in values}
    except (ValueError, AttributeError, TypeError):
        pass
    return set()


def record(
    db: sqlite3.Connection,
    campus: UUID,
    who: str,
    kind: str,
    flow: str,
    value: int | None = None,
    tag: str = "",
    unique: str | None = None,
) -> None:
    db.execute(
        "INSERT OR IGNORE INTO product_events VALUES (?,?,?,?,?,?,?,?)",
        (
            str(campus),
            who,
            kind,
            flow,
            int(time() * 1000),
            value,
            tag,
            unique or str(uuid4()),
        ),
    )


def group_event(campus: UUID, room: UUID, savings: int | None = None) -> None:
    # The room store commits independently. Reporting must not break group creation.
    try:
        with transaction() as db:
            record(
                db,
                campus,
                "",
                GROUP if savings is None else SOLVE,
                str(room),
                savings,
                unique=str(room),
            )
    except HTTPException:
        import logging

        logging.getLogger(__name__).warning("Group analytics unavailable")


class Signal(Input):
    kind: Literal["recommendation_requested", "recommendation_viewed"]
    campus_id: UUID
    decision_id: UUID
    budget: int | None = Field(None, strict=True, ge=0, le=10000000)
    category: str = Field("", max_length=60)


@router.post("/event")
def signal(
    body: Signal, data: Data, binding: Binding, authorization: Auth = None
) -> None:
    with transaction() as db:
        subject, _ = identity(db, authorization, binding)
        who = actor(db, subject)
        campus = body.campus_id
        stores(data, campus)
        flow = str(body.decision_id)
        if body.kind == VIEW:
            if not seen(db, campus, who, REQUEST, flow):
                raise HTTPException(409)
            record(db, campus, who, VIEW, flow, unique=flow)
        else:
            labels = {
                "breakfast",
                "lunch",
                "dinner",
                "snack",
                "dessert",
                "dosa",
                "idli",
                "biryani",
                "paratha",
                "pizza",
                "burger",
                "thali",
                "momos",
                "roll",
                "noodles",
                "rice",
                "dal",
                "paneer",
                "pasta",
                "sandwich",
                "poha",
                "khichdi",
                "chicken",
                "chaat",
                "pav bhaji",
            } | {d.cuisine.casefold() for d in data.dishes}
            category = body.category.casefold()
            if category not in labels:
                category = next(
                    (word for word in category.split() if word in labels), ""
                )
            record(
                db,
                campus,
                who,
                REQUEST,
                flow,
                body.budget,
                category.title() if category in labels else "Unspecified",
                flow,
            )


def seen(db: sqlite3.Connection, campus: UUID, who: str, kind: str, flow: str) -> bool:
    return (
        db.execute(
            "SELECT 1 FROM product_events WHERE campus=? AND actor=? AND kind=? AND flow=?",
            (str(campus), who, kind, flow),
        ).fetchone()
        is not None
    )


def cart_flow(db: sqlite3.Connection, who: str) -> str:
    row = db.execute("SELECT flow FROM cart_links WHERE actor=?", (who,)).fetchone()
    return row[0] if row else str(uuid4())


def cart_update(
    db: sqlite3.Connection,
    who: str,
    campus: UUID,
    old: dict[UUID, int],
    new: dict[UUID, int],
    decision: UUID | None,
) -> None:
    link = db.execute(
        "SELECT flow,dish FROM cart_links WHERE actor=?", (who,)
    ).fetchone()
    if link and UUID(link[1]) not in new:
        db.execute("DELETE FROM cart_links WHERE actor=?", (who,))
        link = None
    added = [i for i, n in new.items() if n > old.get(i, 0)]
    if not added:
        return
    flow = link[0] if link else str(uuid4())
    selected = (
        decision
        and seen(db, campus, who, VIEW, str(decision))
        and not seen(db, campus, who, ORDER, str(decision))
    )
    if selected:
        flow = str(decision)
        record(db, campus, who, SELECT, flow, unique=flow)
    if selected or not link:
        db.execute(
            "INSERT OR REPLACE INTO cart_links VALUES (?,?,?)",
            (who, flow, str(added[0])),
        )
    for i in added:
        record(db, campus, who, ADD, flow, new[i] - old.get(i, 0))
