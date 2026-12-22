from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from .fixtures import SIDES
from .models import (
    Campus,
    Catalogue,
    Coupon,
    Diet,
    Dish,
    Item,
    Restaurant,
    Rule,
    Taste,
    Window,
)
from .pricing import Quote, quote
from .store import Unavailable, catalogue


def check_query(request: Request) -> None:
    # A repeated diet or cap must never silently override another value.
    params = request.query_params
    if len(params.multi_items()) != len(params):
        raise HTTPException(422)
    for name in ("weekday", "budget_paise", "max_minutes", "limit", "offset"):
        value = params.get(name)
        if value is not None and not (value.isascii() and value.isdecimal()):
            raise HTTPException(422)
    if request.url.path in ("/v1/campuses", "/v1/health/ready") and params:
        raise HTTPException(422)


router = APIRouter(
    prefix="/v1", tags=["Synthetic catalogue"], dependencies=[Depends(check_query)]
)
Data = Annotated[Catalogue, Depends(catalogue)]


class Response[T](BaseModel):
    request_id: UUID = Field(default_factory=uuid4)
    demo_data: Literal[True] = True
    simulated: Literal[True] = True
    data: T


class Browse(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    campus_id: UUID
    q: str | None = Field(None, min_length=1, max_length=80)
    cuisine: str | None = Field(None, min_length=1, max_length=60)
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0, le=10000)


class Filters(Browse):
    restaurant_id: UUID | None = None
    diet: Diet | None = None
    taste: Taste | None = None
    budget_paise: int | None = Field(None, ge=0, le=10000000)
    max_minutes: int | None = Field(None, ge=1, le=180)


class Page[T](BaseModel):
    items: list[T]
    total: int


class StoreInfo(BaseModel):
    restaurant: Restaurant
    pricing: Rule
    coupons: list[Coupon]


class Listing(BaseModel):
    dish: Dish
    quote: Quote


def main_dish(data: Catalogue, w: Window) -> Item | None:
    return next(
        (
            item
            for item in data.mess_items
            if item.window_id == w.id and item.verified and item.name not in SIDES
        ),
        None,
    )


class Meal(BaseModel):
    main_id: UUID | None
    window: Window
    items: list[Item]


def stores(data: Catalogue, campus_id: UUID) -> dict[UUID, Restaurant]:
    if not any(c.id == campus_id for c in data.campuses):
        raise HTTPException(404)
    return {r.id: r for r in data.restaurants if r.active and r.campus_id == campus_id}


def matches(name: str, cuisine: str, f: Browse) -> bool:
    return (not f.q or f.q.casefold() in name.casefold()) and (
        not f.cuisine or cuisine.casefold() == f.cuisine.casefold()
    )


@router.get("/health/ready")
def ready(data: Data) -> Response[dict[str, str]]:
    if not all(getattr(data, name) for name in Catalogue.model_fields):
        raise Unavailable
    return Response(data={"status": "ok"})


@router.get("/campuses")
def campuses(data: Data) -> Response[list[Campus]]:
    return Response(data=sorted(data.campuses, key=lambda c: c.name))


@router.get("/restaurants")
def restaurants(data: Data, f: Annotated[Browse, Query()]) -> Response[Page[StoreInfo]]:
    rules = {r.id: r for r in data.pricing_rules}
    rows = [
        StoreInfo(
            restaurant=s,
            pricing=rules[s.rule_id],
            coupons=sorted(
                [c for c in data.coupons if c.restaurant_id == s.id], key=lambda c: c.id
            ),
        )
        for s in stores(data, f.campus_id).values()
        if matches(s.name, s.cuisine, f)
    ]
    rows.sort(key=lambda r: (r.restaurant.name, r.restaurant.id))
    return Response(
        data=Page(items=rows[f.offset : f.offset + f.limit], total=len(rows))
    )


@router.get("/foods")
def foods(data: Data, f: Annotated[Filters, Query()]) -> Response[Page[Listing]]:
    available = stores(data, f.campus_id)
    if f.restaurant_id and f.restaurant_id not in available:
        raise HTTPException(404)
    rules = {r.id: r for r in data.pricing_rules}
    now = datetime.now(UTC)
    rows = []
    for d in data.dishes:
        store = available.get(d.restaurant_id)
        if (
            not store
            or not d.stock
            or (f.restaurant_id and store.id != f.restaurant_id)
        ):
            continue
        if (
            f.diet
            and d.diet != f.diet
            and not (f.diet == "vegetarian" and d.diet == "vegan")
        ):
            continue
        if (f.max_minutes and d.eta_minutes > f.max_minutes) or (
            f.taste and f.taste not in d.tastes
        ):
            continue
        if not matches(d.name, d.cuisine, f):
            continue
        price = quote(d, store, rules[store.rule_id], data.coupons, now)
        if f.budget_paise is None or price.total_paise <= f.budget_paise:
            rows.append(Listing(dish=d, quote=price))
    rows.sort(key=lambda r: (r.quote.total_paise, r.dish.id))
    return Response(
        data=Page(items=rows[f.offset : f.offset + f.limit], total=len(rows))
    )


class Schedule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    campus_id: UUID
    weekday: int | None = Field(None, ge=1, le=7)


@router.get("/mess/menu")
def menu(data: Data, f: Annotated[Schedule, Query()]) -> Response[list[Meal]]:
    stores(data, f.campus_id)
    rows = [
        Meal(
            main_id=main.id if (main := main_dish(data, w)) else None,
            window=w,
            items=sorted(
                [i for i in data.mess_items if i.window_id == w.id and i.verified],
                key=lambda i: i.name,
            ),
        )
        for w in data.mess_windows
        if w.campus_id == f.campus_id and (not f.weekday or f.weekday == w.weekday)
    ]
    return Response(
        data=sorted(rows, key=lambda m: (m.window.weekday, m.window.start_minute))
    )
