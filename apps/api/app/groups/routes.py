import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException

from ..accounts.events import group_event
from ..catalogue.models import Catalogue
from ..catalogue.pricing import basket_quote
from ..catalogue.routes import Data, Response, stores
from ..recommendations.engine import compatible
from . import store
from .models import (
    GroupView,
    Join,
    Member,
    Preview,
    Revision,
    Room,
    Roster,
    Start,
    Submission,
    Summary,
)
from .optimizer import Proposal, optimize

router = APIRouter(prefix="/v1/groups", tags=["Group meals"])


def identity(authorization: Annotated[str | None, Header()] = None) -> str:
    if not authorization or not re.fullmatch(r"Bearer [a-f0-9]{64}", authorization):
        raise HTTPException(401)
    return store.digest(authorization[7:])


User = Annotated[str, Depends(identity)]


def member(group_id: UUID, user: User) -> tuple[Room, int]:
    room = store.lookup(str(group_id))
    for i, m in enumerate(room.members):
        if m.identity == user:
            return room, i
    raise HTTPException(404)


Access = Annotated[tuple[Room, int], Depends(member)]


def current(room: Room, data: Catalogue) -> Proposal | None:
    result = room.proposal
    now = datetime.now(UTC)
    if not result or result.quote.expires_at <= now:
        return None
    restaurant = stores(data, room.campus_id).get(result.restaurant_id)
    items = {d.id: d for d in data.dishes}
    ids = [m.dish_id for m in result.meals]
    if not restaurant or any(
        i not in items or items[i].stock < ids.count(i) for i in ids
    ):
        return None

    for participant, i, meal in zip(room.members, ids, result.meals, strict=True):
        p = participant.preferences
        d = items[i]
        if (
            not p
            or not compatible(d, p)
            or (p.minutes is not None and result.eta_minutes > p.minutes)
            or d.eta_minutes > result.eta_minutes
            or meal.total > p.budget
            or d.price_paise != meal.food
            or d.packaging_paise != meal.packaging
            or d.restaurant_id != restaurant.id
            or d.name != meal.dish
        ):
            return None
    rule = next(r for r in data.pricing_rules if r.id == restaurant.rule_id)
    q = basket_quote([(items[i], 1) for i in ids], restaurant, rule, data.coupons, now)
    if q.model_dump(exclude={"expires_at"}) != result.quote.model_dump(
        exclude={"expires_at"}
    ):
        return None
    return result


def view(
    room: Room, pos: int, data: Catalogue, code: str | None = None
) -> Response[GroupView]:
    result = current(room, data)
    summary = (
        Summary(
            restaurant=result.restaurant,
            lowest=result.lowest,
            combined=result.combined,
            savings=result.savings,
            separate=result.separate,
            total=result.quote.total_paise,
            delivery=result.quote.delivery_paise,
            eta_minutes=result.eta_minutes,
            expires_at=min(room.expires_at, result.quote.expires_at),
            own=result.meals[pos],
        )
        if result
        else None
    )
    roster = [
        Roster(
            name=m.name,
            ready=m.preferences is not None,
            dish=result.meals[i].dish if result else None,
        )
        for i, m in enumerate(room.members)
    ]
    return Response(
        data=GroupView(
            id=room.id,
            revision=room.revision,
            campus_id=room.campus_id,
            expires_at=room.expires_at,
            code=code,
            position=pos,
            members=roster,
            preferences=room.members[pos].preferences,
            conflict=room.conflict,
            result=summary,
        )
    )


@router.post("/preview")
def preview(body: Preview, data: Data) -> Response[Proposal | None]:
    stores(data, body.campus_id)
    return Response(
        data=optimize(data, body.campus_id, [*body.people], datetime.now(UTC))
    )


@router.post("", status_code=201)
def start(body: Start, user: User, data: Data) -> Response[GroupView]:
    stores(data, body.campus_id)
    code = "".join(
        secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(12)
    )
    room = Room(
        campus_id=body.campus_id,
        expires_at=datetime.now(UTC) + timedelta(minutes=30),
        members=[Member(identity=user, name=body.name)],
    )
    store.create(room, code)
    group_event(room.campus_id, room.id)
    return view(room, 0, data, code)


@router.post("/join")
def join(body: Join, user: User, data: Data) -> Response[GroupView]:
    room = store.lookup(body.code, invite=True)
    if room.campus_id != body.campus_id:
        raise HTTPException(404)
    for i, m in enumerate(room.members):
        if m.identity == user:
            return view(room, i, data)
    if len(room.members) >= 6:
        raise HTTPException(409)
    room.members.append(Member(identity=user, name=body.name))
    room.proposal = None
    room.conflict = False
    store.save(room)
    return view(room, len(room.members) - 1, data)


@router.get("/{group_id}")
@router.get("/{group_id}/consensus")
def read(access: Access, data: Data) -> Response[GroupView]:
    return view(*access, data)


@router.put("/{group_id}/preferences")
def confirm(body: Submission, access: Access, data: Data) -> Response[GroupView]:
    room, pos = access
    if body.revision != room.revision:
        raise HTTPException(409)
    room.members[pos].preferences = body.preferences
    room.proposal = None
    room.conflict = False
    store.save(room)
    return view(room, pos, data)


@router.post("/{group_id}/consensus")
def consensus(body: Revision, access: Access, data: Data) -> Response[GroupView]:
    room, pos = access
    if pos != 0:
        raise HTTPException(403)
    people = [m.preferences for m in room.members if m.preferences]
    if (
        body.revision != room.revision
        or len(people) < 2
        or len(people) != len(room.members)
    ):
        raise HTTPException(409)
    room.proposal = optimize(data, room.campus_id, [*people], datetime.now(UTC))
    room.conflict = room.proposal is None
    store.save(room)
    if room.proposal:
        group_event(
            room.campus_id,
            room.id,
            room.proposal.quote.delivery_paise * (len(people) - 1),
        )
    return view(room, pos, data)
