"""Account-scoped profile, basket and simulated order ledger."""

import sqlite3
from datetime import UTC, datetime, timedelta, timezone
from time import time
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Header, HTTPException
from pydantic import Field

from ..catalogue.models import Catalogue, Diet
from ..catalogue.preview import Line
from ..catalogue.pricing import Quote, basket_quote
from ..catalogue.routes import Data, stores
from ..intent.models import Term
from ..recommendations.engine import compatible
from ..recommendations.models import Input, MenuEntry, Preference
from . import analytics
from . import events as ev
from .auth import Auth, Binding, digest, identity, provider, router, transaction

__all__ = ["analytics", "router"]


class Vote(Input):
    vote: Literal[-1, 1]
    name: Term


class Memory(Input):
    since: Annotated[int, Field(strict=True, ge=0)] | None = None
    cuisines: dict[Term, Annotated[int, Field(strict=True, ge=0, le=100)]] = Field(
        default_factory=dict, max_length=200
    )
    disliked: list[Term] = Field(default_factory=list, max_length=20)
    feedback: dict[UUID, Vote] = Field(default_factory=dict, max_length=50)


class Profile(Input):
    name: str = Field(default="Aarav", min_length=1, max_length=32)
    campus: UUID
    diet: Diet | Literal["any"] = "any"
    target: int = Field(default=100000, strict=True, gt=0, le=10000000)
    favorites: list[UUID] = Field(default_factory=list, max_length=200)
    cart: list[Line] = Field(default_factory=list, max_length=20)
    cap: int | None = Field(default=None, strict=True, ge=0, le=10000000)
    coupon: str = Field(default="", max_length=32, pattern="^[A-Z0-9_-]*$")
    mess: list[str] = Field(default_factory=list, max_length=500)
    memory: Memory = Field(default_factory=Memory)
    entries: dict[UUID, MenuEntry] = Field(default_factory=dict, max_length=63)
    choices: dict[str, str] = Field(default_factory=dict, max_length=500)


class LearnedDish(Input):
    id: UUID
    name: str
    cuisine: str


Rating = Annotated[int, Field(strict=True, ge=1, le=5)]


class Receipt(Input):
    id: UUID
    at: int
    campus: str
    eta: int
    items: str
    total: int
    quote: Quote
    rating: Rating | None = None
    dishes: list[LearnedDish] | None = None


Version = Annotated[int, Field(strict=True, ge=0)]


class State(Input):
    version: Version
    profile: Profile
    orders: list[Receipt]
    binding: UUID
    guest: bool
    reporting_id: UUID
    analyst_campuses: list[UUID]


class Account(Input):
    demo: bool
    remaining_seconds: int
    state: State | None


def read(db: sqlite3.Connection, subject: str, binding: UUID, data: Catalogue) -> State:
    version, raw = db.execute(
        "SELECT version,profile FROM students WHERE subject=?", (subject,)
    ).fetchone()
    campus = next((c for c in data.campuses if c.city == "Bengaluru"), data.campuses[0])
    profile = Profile.model_validate_json(raw) if raw else Profile(campus=campus.id)
    orders = [
        Receipt.model_validate_json(row[0])
        for row in db.execute(
            "SELECT payload FROM receipts WHERE subject=? ORDER BY rowid DESC",
            (subject,),
        )
    ]
    who = ev.actor(db, subject)
    return State(
        reporting_id=UUID(who),
        analyst_campuses=[c.id for c in data.campuses if str(c.id) in ev.grants(who)],
        version=version,
        profile=profile,
        orders=orders,
        binding=binding,
        guest=subject.startswith("guest:"),
    )


def persist(db: sqlite3.Connection, subject: str, state: State) -> None:
    state.version += 1
    db.execute(
        "UPDATE students SET profile=?,version=? WHERE subject=?",
        (state.profile.model_dump_json(), state.version, subject),
    )


@router.get("/me")
def me(data: Data, authorization: Auth = None) -> Account:
    demo = not provider()
    if not authorization:
        return Account(demo=demo, state=None, remaining_seconds=0)
    with transaction() as db:
        subject, binding = identity(db, authorization)
        expiry = db.execute(
            "SELECT expires FROM sessions WHERE digest=?", (digest(authorization),)
        ).fetchone()[0]
        return Account(
            demo=demo,
            state=read(db, subject, binding, data),
            remaining_seconds=max(1, expiry - int(time())),
        )


def price(data: Catalogue, p: Profile, now: datetime) -> Quote:
    available = stores(data, p.campus)
    quantities = {line.id: line.quantity for line in p.cart}
    lines = [
        (d, quantities[d.id])
        for d in data.dishes
        if d.id in quantities and d.stock >= quantities[d.id]
    ]
    if (
        not lines
        or len(lines) != len(p.cart)
        or len({d.restaurant_id for d, _ in lines}) != 1
    ):
        raise HTTPException(422)
    store = available.get(lines[0][0].restaurant_id)
    if not store or any(not compatible(d, Preference(diet=p.diet)) for d, _ in lines):
        raise HTTPException(422)
    rule = next(r for r in data.pricing_rules if r.id == store.rule_id)
    coupons = [c for c in data.coupons if not p.coupon or c.code == p.coupon]
    quote = basket_quote(lines, store, rule, coupons, now)
    if p.coupon and quote.coupon_id is None:
        raise HTTPException(422)
    return quote


class Save(Input):
    decision_id: UUID | None = None
    version: Version
    profile: Profile


@router.post("/save")
def save(body: Save, data: Data, binding: Binding, authorization: Auth = None) -> State:
    with transaction() as db:
        subject, _ = identity(db, authorization, binding)
        state = read(db, subject, binding, data)
        if state.version != body.version:
            raise HTTPException(409)
        old, p = state.profile, body.profile
        stores(data, p.campus)
        if any(k != e.window_id for k, e in p.entries.items()):
            raise HTTPException(422)
        if p.cart:
            if (
                old.cart
                and old.cap is not None
                and {line.id for line in old.cart} & {line.id for line in p.cart}
                and (p.cap is None or p.cap > old.cap)
            ):
                raise HTTPException(422)
            price(data, p, datetime.now(UTC))
        else:
            p.cap = None
            p.coupon = ""
        if old.memory.since != p.memory.since:
            for order in state.orders:
                order.dishes = None
                update_order(db, subject, order)
        who = str(state.reporting_id)
        for dish_id, feedback_vote in p.memory.feedback.items():
            if old.memory.feedback.get(dish_id) != feedback_vote:
                ev.record(
                    db, p.campus, who, ev.RATE, str(uuid4()), tag="recommendation"
                )
        ev.cart_update(
            db,
            who,
            p.campus,
            {line.id: line.quantity for line in old.cart},
            {line.id: line.quantity for line in p.cart},
            body.decision_id,
        )
        if (
            body.decision_id
            and old.choices != p.choices
            and ev.seen(db, p.campus, who, ev.REQUEST, str(body.decision_id))
        ):
            ev.record(
                db,
                p.campus,
                who,
                ev.MESS,
                str(body.decision_id),
                int(bool(p.choices.keys() - old.choices.keys())),
            )
        state.profile = p
        persist(db, subject, state)
        return state


class Review(Input):
    checkout: bool = Field(False, strict=True)
    version: Version
    coupon: str = Field(max_length=32, pattern="^[A-Z0-9_-]*$")


@router.post("/quote")
def review(
    body: Review, data: Data, binding: Binding, authorization: Auth = None
) -> Quote:
    with transaction() as db:
        subject, _ = identity(db, authorization, binding)
        state = read(db, subject, binding, data)
        if state.version != body.version:
            raise HTTPException(409)
        state.profile.coupon = body.coupon
        bill = price(data, state.profile, datetime.now(UTC))
        db.execute(
            "INSERT OR REPLACE INTO issued_quotes(session_digest,version,payload) VALUES (?,?,?)",
            (digest(authorization), state.version, bill.model_dump_json()),
        )
        if body.checkout:
            who = str(state.reporting_id)
            ev.record(
                db,
                state.profile.campus,
                who,
                ev.START,
                ev.cart_flow(db, who),
                unique=str(state.version),
            )
        return bill


class Checkout(Input):
    version: Version
    quote: Quote
    acknowledge_weekly_overage: bool = Field(strict=True)


class Confirmation(Input):
    receipt: Receipt
    state: State


@router.post("/checkout")
def checkout(
    body: Checkout,
    data: Data,
    binding: Binding,
    idempotency_key: Annotated[UUID, Header()],
    authorization: Auth = None,
) -> Confirmation:
    with transaction() as db:
        subject, _ = identity(db, authorization, binding)
        state = read(db, subject, binding, data)
        request = body.model_dump_json()
        prior = db.execute(
            "SELECT request,id FROM receipts WHERE subject=? AND nonce=?",
            (subject, str(idempotency_key)),
        ).fetchone()
        if prior:
            if prior[0] != request:
                raise HTTPException(409)
            return Confirmation(
                receipt=next(o for o in state.orders if str(o.id) == prior[1]),
                state=state,
            )
        if state.version != body.version:
            raise HTTPException(409)
        now = datetime.now(UTC)
        p = state.profile
        fresh = price(data, p, now)
        issued = db.execute(
            "SELECT payload FROM issued_quotes WHERE session_digest=? AND version=?",
            (digest(authorization), state.version),
        ).fetchone()
        if not issued or Quote.model_validate_json(issued[0]) != body.quote:
            raise HTTPException(409)
        expires = body.quote.expires_at
        if (
            expires.tzinfo is None
            or not now < expires <= fresh.expires_at
            or fresh.model_copy(update={"expires_at": expires}) != body.quote
        ):
            raise HTTPException(409)
        local = now.astimezone(timezone(timedelta(hours=5, minutes=30)))
        monday = local.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
            days=local.weekday()
        )
        spent = sum(o.total for o in state.orders if o.at >= monday.timestamp() * 1000)
        if (p.cap is not None and fresh.total_paise > p.cap) or (
            spent + fresh.total_paise > p.target and not body.acknowledge_weekly_overage
        ):
            raise HTTPException(422)
        dishes = {d.id: d for d in data.dishes}
        receipt = Receipt(
            id=uuid4(),
            at=int(now.timestamp() * 1000),
            campus=next(c.name for c in data.campuses if c.id == p.campus),
            eta=max(dishes[line.id].eta_minutes for line in p.cart),
            items=", ".join(
                f"{line.quantity} × {dishes[line.id].name}" for line in p.cart
            ),
            total=fresh.total_paise,
            quote=fresh,
            dishes=[
                LearnedDish(
                    id=line.id,
                    name=dishes[line.id].name,
                    cuisine=dishes[line.id].cuisine,
                )
                for line in p.cart
            ]
            if p.memory.since is not None
            else None,
        )
        db.execute(
            "INSERT INTO receipts VALUES (?,?,?,?,?)",
            (
                str(receipt.id),
                subject,
                str(idempotency_key),
                request,
                receipt.model_dump_json(),
            ),
        )
        who = str(state.reporting_id)
        flow = ev.cart_flow(db, who)
        ev.record(db, p.campus, who, ev.START, flow, unique=str(state.version))
        ev.record(
            db,
            p.campus,
            who,
            ev.ORDER,
            flow,
            receipt.total,
            str(p.cap) if p.cap is not None else "",
            str(receipt.id),
        )
        db.execute("DELETE FROM cart_links WHERE actor=?", (who,))
        state.orders.insert(0, receipt)
        p.cart = []
        p.cap = None
        p.coupon = ""
        persist(db, subject, state)
        return Confirmation(receipt=receipt, state=state)


def update_order(db: sqlite3.Connection, subject: str, receipt: Receipt) -> None:
    db.execute(
        "UPDATE receipts SET payload=? WHERE id=? AND subject=?",
        (receipt.model_dump_json(), str(receipt.id), subject),
    )


class Feedback(Input):
    order_id: UUID
    rating: Rating


@router.post("/feedback")
def feedback(
    body: Feedback, data: Data, binding: Binding, authorization: Auth = None
) -> State:
    with transaction() as db:
        subject, _ = identity(db, authorization, binding)
        state = read(db, subject, binding, data)
        receipt = next((o for o in state.orders if o.id == body.order_id), None)
        if not receipt:
            raise HTTPException(404)
        who = str(state.reporting_id)
        row = db.execute(
            "SELECT campus FROM product_events WHERE actor=? AND kind=? AND dedup=?",
            (who, ev.ORDER, str(receipt.id)),
        ).fetchone()
        campus = (
            UUID(row[0])
            if row
            else next((c.id for c in data.campuses if c.name == receipt.campus), None)
        )
        if campus:
            ev.record(db, campus, who, ev.RATE, str(receipt.id), body.rating)
        receipt.rating = body.rating
        update_order(db, subject, receipt)
        persist(db, subject, state)
        return state
