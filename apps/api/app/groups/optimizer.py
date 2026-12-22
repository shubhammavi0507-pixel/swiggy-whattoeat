"""One portion per diner. Search every feasible prefix, merging equivalent states."""

from dataclasses import dataclass
from datetime import datetime
from functools import cache
from uuid import UUID

from pydantic import BaseModel

from ..catalogue.models import Catalogue
from ..catalogue.pricing import Quote, basket_quote, quote, tax_on
from ..recommendations.engine import compatible
from ..recommendations.models import Preference
from ..recommendations.scoring import score


class Portion(BaseModel):
    dish_id: UUID
    dish: str
    score: int
    food: int
    packaging: int
    delivery: int
    platform: int
    discount: int
    tax: int
    total: int


class Proposal(BaseModel):
    restaurant_id: UUID
    restaurant: str
    meals: list[Portion]
    quote: Quote
    lowest: int
    combined: int
    separate: int
    savings: int
    eta_minutes: int


def split(amount: int, count: int, index: int) -> int:
    whole, extra = divmod(amount, count)
    return whole + int(index < extra)


@dataclass(frozen=True)
class Partial:
    meals: tuple[Portion, ...] = ()
    combined: int = 0
    cost: int = 0


def optimize(
    data: Catalogue, campus: UUID, people: list[Preference], now: datetime
) -> Proposal | None:
    n = len(people)
    if not 2 <= n <= 6 or any(p.budget is None for p in people):
        raise ValueError("Each of 2–6 diners needs a budget")
    best: Proposal | None = None
    deadline = min((p.minutes for p in people if p.minutes is not None), default=180)
    rules = {r.id: r for r in data.pricing_rules}
    menu = {d.id: d for d in data.dishes if d.stock}
    for store in sorted(data.restaurants, key=lambda s: s.id):
        if not store.active or store.campus_id != campus:
            continue
        rule = rules[store.rule_id]
        options = [
            sorted(
                (
                    d
                    for d in menu.values()
                    if d.restaurant_id == store.id
                    and compatible(d, p)
                    and d.eta_minutes <= deadline
                    and all(
                        word in d.name.casefold() for word in p.term.casefold().split()
                    )
                ),
                key=lambda d: d.id,
            )
            for p in people
        ]
        if not all(options):
            continue
        discounts = {0} | {
            c.discount_paise
            for c in data.coupons
            if c.restaurant_id == store.id and c.starts_at <= now < c.ends_at
        }

        @cache
        def satisfaction(i: int, did: UUID, cost: int, rating: int | None) -> int:
            return sum(score((menu[did],), people[i], cost, rating, set())[0].values())

        for discount in sorted(discounts):
            # For a fixed coupon the next charge depends only on prior net food.
            # Retain the best sum then cost per subtotal, score floor and scarce stock.
            states: dict[tuple[int, int, tuple[UUID, ...]], Partial] = {
                (0, 100, ()): Partial()
            }
            for i, choices in enumerate(options):
                following: dict[tuple[int, int, tuple[UUID, ...]], Partial] = {}
                delivery = split(store.delivery_paise, n, i)
                platform = split(rule.platform_paise, n, i)
                credit = split(discount, n, i)
                cap = people[i].budget
                assert cap is not None
                for (net, floor, scarce), prior in states.items():
                    for d in choices:
                        if d.price_paise < credit or (
                            d.stock < n and scarce.count(d.id) >= d.stock
                        ):
                            continue
                        after = net + d.price_paise - credit
                        tax = tax_on(after, rule) - tax_on(net, rule)
                        cost = (
                            after - net + delivery + platform + d.packaging_paise + tax
                        )
                        if cost > cap:
                            continue
                        points = satisfaction(i, d.id, cost, store.rating_tenths)
                        low = min(floor, points)
                        if best and low < best.lowest:
                            continue
                        key = (
                            after,
                            low,
                            tuple(sorted((*scarce, d.id))) if d.stock < n else scarce,
                        )
                        combined = prior.combined + points
                        total = prior.cost + cost
                        other = following.get(key)
                        if other and (other.combined, -other.cost) >= (
                            combined,
                            -total,
                        ):
                            continue
                        meal = Portion(
                            dish_id=d.id,
                            dish=d.name,
                            score=points,
                            food=d.price_paise,
                            packaging=d.packaging_paise,
                            delivery=delivery,
                            platform=platform,
                            discount=credit,
                            tax=tax,
                            total=cost,
                        )
                        following[key] = Partial((*prior.meals, meal), combined, total)
                states = following
                if not states:
                    break
            for (_, low, _), candidate in states.items():
                if best and (low, candidate.combined, -candidate.cost) <= (
                    best.lowest,
                    best.combined,
                    -best.quote.total_paise,
                ):
                    continue
                items = [menu[m.dish_id] for m in candidate.meals]
                q = basket_quote(
                    [(d, 1) for d in items], store, rule, data.coupons, now
                )
                if q.discount_paise != discount or q.total_paise != candidate.cost:
                    continue
                separate = sum(
                    quote(d, store, rule, data.coupons, now).total_paise for d in items
                )
                best = Proposal(
                    restaurant_id=store.id,
                    restaurant=store.name,
                    meals=list(candidate.meals),
                    quote=q,
                    lowest=low,
                    combined=candidate.combined,
                    separate=separate,
                    savings=separate - q.total_paise,
                    eta_minutes=max(d.eta_minutes for d in items),
                )
    return best
