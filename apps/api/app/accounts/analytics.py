"""One aggregation path for synthetic scenarios and isolated observed events."""

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from random import Random
from typing import Literal, NamedTuple
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel

from ..catalogue.routes import Data, stores
from ..recommendations.models import Input
from . import events as ev
from .auth import Auth, Binding, identity, router, transaction

IST = timezone(timedelta(hours=5, minutes=30))
DAY = 86400000
Source = Literal["synthetic", "observed"]


class Query(Input):
    campus_id: UUID
    start: date
    end: date
    source: Source


class Event(NamedTuple):
    actor: str
    kind: str
    flow: str
    at: int
    value: int | None = None
    tag: str = ""


class Daily(BaseModel):
    day: date
    requests: int = 0
    selected: int = 0
    orders: int = 0
    value: int = 0
    mess: int = 0


class Report(BaseModel):
    source: Source
    daily: list[Daily]
    counts: dict[str, int]
    funnel: dict[str, int]
    categories: dict[str, int]
    budgets: dict[str, int]
    decision_ms: int | None
    returning: int
    users: int
    capped: int
    compliant: int
    ratings: int
    stars: float | None
    groups: int
    optimized: int
    savings: int
    value: int
    orders: int
    mess: int


def midnight(day: date) -> int:
    return int(datetime.combine(day, time.min, IST).timestamp() * 1000)


def scenarios(campus: UUID, today: date) -> list[Event]:
    out = []
    for offset in range(30):
        day = today - timedelta(days=offset)
        rng = Random(f"{campus}/{day}")
        for i in range(rng.randint(37, 92)):
            at = midnight(day) + rng.randint(8, 21) * 3600000
            flow = f"{day}/{i}"
            who = str(rng.randrange(190))
            cap = rng.choice(
                [8000, 10000, 12000, 15000, 15000, 18000, 20000, 25000, None]
            )
            category = rng.choice(
                [
                    "Dosa",
                    "Dosa",
                    "Biryani",
                    "Biryani",
                    "Biryani",
                    "Thali",
                    "Roll",
                    "Momos",
                    "Paratha",
                    "Pizza",
                    "Unspecified",
                ]
            )
            out.append(Event(who, ev.REQUEST, flow, at, cap, category))
            if rng.random() < 0.08:
                continue
            out.append(Event(who, ev.VIEW, flow, at + 700))
            if rng.random() < 0.15:
                out.append(Event(who, ev.MESS, flow, at + 20000, 1))
                continue
            if rng.random() < 0.36:
                continue
            at += rng.randrange(8000, 99000)
            out.extend([Event(who, ev.SELECT, flow, at), Event(who, ev.ADD, flow, at)])
            if rng.random() < 0.18:
                continue
            out.append(Event(who, ev.START, flow, at + 6000))
            if rng.random() < 0.18:
                continue
            price = rng.randint(60, (cap or 22000) // 100) * 100
            out.append(Event(who, ev.ORDER, flow, at + 15000, price, str(cap or "")))
            if rng.random() < 0.58:
                out.append(
                    Event(
                        who, ev.RATE, flow, at + 1800000, rng.choice([2, 3, 4, 4, 5, 5])
                    )
                )
        for i in range(rng.randint(3, 12)):
            at = midnight(day) + 68000000
            flow = f"group/{day}/{i}"
            out.append(Event("", ev.GROUP, flow, at))
            if rng.random() < 0.71:
                out.append(
                    Event(
                        "",
                        ev.SOLVE,
                        flow,
                        at + 30000,
                        rng.choice([800, 1200, 1500]) * rng.randrange(1, 6),
                    )
                )
    return out


def aggregate(query: Query, events: list[Event]) -> Report:
    start = midnight(query.start)
    days = (query.end - query.start).days + 1
    daily = [Daily(day=query.start + timedelta(days=i)) for i in range(days)]
    counts = dict.fromkeys(ev.KINDS, 0)
    groups: set[str] = set()
    solved: dict[str, int] = {}
    ratings: dict[tuple[str, str], int] = {}
    users: dict[str, set[int]] = defaultdict(set)
    budgets = dict.fromkeys(
        ["Below ₹100", "₹100–149", "₹150–199", "₹200+", "No cap"], 0
    )
    categories: Counter[str] = Counter()
    steps: dict[tuple[str, str], dict[str, Event]] = {}
    capped = compliant = 0
    for e in sorted(events, key=lambda e: e.at):
        index = (e.at - start) // DAY
        key = (e.actor, e.flow)
        if 0 <= index < days:
            row = daily[index]
            counts[e.kind] += 1
            if e.kind == ev.REQUEST:
                row.requests += 1
                steps[key] = {}
                users[e.actor].add(index)
                categories[e.tag] += 1
                cap = e.value
                bucket = (
                    "No cap"
                    if cap is None
                    else "Below ₹100"
                    if cap < 10000
                    else "₹100–149"
                    if cap < 15000
                    else "₹150–199"
                    if cap < 20000
                    else "₹200+"
                )
                budgets[bucket] += 1
            elif e.kind == ev.GROUP:
                groups.add(e.flow)
            elif e.kind == ev.ORDER:
                row.orders += 1
                row.value += e.value or 0
                if e.tag:
                    capped += 1
                    compliant += int((e.value or 0) <= int(e.tag))
            elif e.kind == ev.RATE and e.value is not None:
                ratings[key] = e.value or 0
        if e.kind == ev.SOLVE and e.flow in groups:
            solved.setdefault(e.flow, e.value or 0)
        if key in steps:
            if e.kind == ev.MESS:
                steps[key][e.kind] = e
            else:
                steps[key].setdefault(e.kind, e)
    funnel = dict.fromkeys(
        [ev.REQUEST, ev.VIEW, ev.SELECT, ev.ADD, ev.START, ev.ORDER], 0
    )
    times: list[int] = []
    for journey in steps.values():
        request = journey[ev.REQUEST]
        row = daily[(request.at - start) // DAY]
        for kind in funnel:
            if kind not in journey:
                break
            funnel[kind] += 1
        if ev.SELECT in journey:
            row.selected += 1
            times.append(journey[ev.SELECT].at - request.at)
        if ev.MESS in journey and journey[ev.MESS].value and ev.ORDER not in journey:
            row.mess += 1
    return Report(
        source=query.source,
        daily=daily,
        counts=counts,
        funnel=funnel,
        categories=dict(categories.most_common()),
        budgets=budgets,
        decision_ms=round(sum(times) / len(times)) if times else None,
        returning=sum(len(v) > 1 for v in users.values()),
        users=len(users),
        capped=capped,
        compliant=compliant,
        ratings=len(ratings),
        stars=round(sum(ratings.values()) / len(ratings), 2) if ratings else None,
        groups=len(groups),
        optimized=len(solved),
        savings=sum(solved.values()),
        value=sum(d.value for d in daily),
        orders=sum(d.orders for d in daily),
        mess=sum(d.mess for d in daily),
    )


@router.post("/analytics")
def report(
    body: Query, data: Data, binding: Binding, authorization: Auth = None
) -> Report:
    if not 0 <= (body.end - body.start).days < 90 or body.start.year < 1970:
        raise HTTPException(422)
    stores(data, body.campus_id)
    with transaction() as db:
        subject, _ = identity(db, authorization, binding)
        if body.source == "observed":
            if str(body.campus_id) not in ev.grants(ev.actor(db, subject)):
                raise HTTPException(403)
            rows = [
                Event(*r)
                for r in db.execute(
                    """WITH cohorts AS (
                        SELECT actor,flow FROM product_events
                        WHERE campus=:campus AND at>=:start AND at<:end AND kind IN (:request,:group)
                    )
                    SELECT actor,kind,flow,at,value,tag FROM product_events
                    WHERE campus=:campus AND at>=:start
                    AND (at<:end OR (actor,flow) IN (SELECT actor,flow FROM cohorts))
                    ORDER BY at,rowid""",
                    {
                        "campus": str(body.campus_id),
                        "start": midnight(body.start),
                        "end": midnight(body.end) + DAY,
                        "request": ev.REQUEST,
                        "group": ev.GROUP,
                    },
                )
            ]
    if body.source == "synthetic":
        rows = scenarios(body.campus_id, datetime.now(IST).date())
    return aggregate(body, rows)
