"""Stateless demo calculations for the student UI. No account or order writes."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import Field

from ..recommendations.engine import rank
from ..recommendations.models import Input, Match, Request
from .pricing import Quote, basket_quote
from .routes import Data, Response, stores

router = APIRouter(prefix="/v1/demo", tags=["Demo previews"])


@router.post("/matches")
def matches(body: Request, data: Data) -> Response[list[Match]]:
    return Response(
        data=rank(
            data,
            stores(data, body.campus_id),
            body.people,
            datetime.now(UTC),
            mode="single",
        ).matches
    )


class Line(Input):
    id: UUID
    quantity: int = Field(strict=True, ge=1, le=20)


class Cart(Input):
    campus_id: UUID
    lines: list[Line] = Field(min_length=1, max_length=20)


@router.post("/quote")
def basket(body: Cart, data: Data) -> Response[Quote]:
    available = stores(data, body.campus_id)
    counts = {line.id: line.quantity for line in body.lines}
    lines = [
        (d, counts[d.id])
        for d in data.dishes
        if d.id in counts and d.stock >= counts[d.id]
    ]
    if len(lines) != len(body.lines) or len({d.restaurant_id for d, _ in lines}) != 1:
        raise HTTPException(422)
    store = available.get(lines[0][0].restaurant_id)
    if not store:
        raise HTTPException(404)
    rule = next(r for r in data.pricing_rules if r.id == store.rule_id)
    return Response(
        data=basket_quote(lines, store, rule, data.coupons, datetime.now(UTC))
    )
