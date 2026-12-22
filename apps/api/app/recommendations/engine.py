import re
from datetime import datetime
from itertools import combinations
from uuid import UUID

from ..catalogue.models import Catalogue, Dish, Restaurant
from ..catalogue.pricing import basket_quote
from ..intent.vocabulary import ALLERGENS
from .models import Decision, FoodMemory, Match, Mode, Preference
from .scoring import score

# Only these named dishes can be excluded without an ingredient inventory.
DISH_EXCLUSIONS = {"pizza", "burger", "dosa", "biryani", "pasta", "non-veg"}


ALLERGEN_FAMILIES = (
    {"nuts", "tree nuts", "almond", "cashew", "peanut"},
    {"milk", "dairy"},
    {"gluten", "wheat"},
    {"shellfish", "shrimp", "prawn"},
)


def allergen_keys(terms: list[str]) -> set[str]:
    keys: set[str] = set()
    for term in terms:
        name = term.casefold()
        key = next(
            (k for k, pattern in ALLERGENS.items() if re.fullmatch(pattern, name)), name
        )
        keys.add(key)
    return keys


def compatible(d: Dish, p: Preference) -> bool:
    if p.diet not in ("any", d.diet) and not (
        p.diet == "vegetarian" and d.diet == "vegan"
    ):
        return False
    if p.allergens:
        if d.allergens is None:
            return False
        known = allergen_keys(d.allergens)
        denied = allergen_keys(p.allergens)
        if not (denied | known).issubset(ALLERGENS) or denied & known:
            return False
        if any(family & known and family & denied for family in ALLERGEN_FAMILIES):
            return False
    for name in p.excluded_foods:
        key = name.casefold()
        if (
            key not in DISH_EXCLUSIONS
            or key in d.name.casefold()
            or (key == "non-veg" and d.diet == "non-vegetarian")
        ):
            return False
    return True


def rank(
    data: Catalogue,
    stores: dict[UUID, Restaurant],
    people: list[Preference],
    now: datetime,
    *,
    mode: Mode = "auto",
    recent_ids: list[UUID] | None = None,
    memory: FoodMemory | None = None,
    cheapest: bool = False,
    surprise: int | None = None,
) -> Decision:
    n = len(people)
    result = Decision(preferences=people[0])
    recent = {str(i) for i in recent_ids or []}
    rules = {r.id: r for r in data.pricing_rules}
    stocked = [d for d in data.dishes if d.restaurant_id in stores and d.stock >= n]
    safe = [d for d in stocked if all(compatible(d, p) for p in people)]
    timely = [
        d
        for d in safe
        if all(p.minutes is None or d.eta_minutes <= p.minutes for p in people)
    ]
    if not stocked:
        result.limitation = "No campus meals are in stock."
        result.alternatives = ["Check again later."]
    elif not safe:
        result.limitation = (
            "No available meal meets all dietary and ingredient restrictions."
        )
        if any(p.allergens for p in people):
            result.limitation = (
                "No eligible meal has verified coverage for your allergens."
            )
        result.alternatives = ["Check ingredients directly with the kitchen."]
    elif not timely:
        result.limitation = "No eligible meal arrives within your time limit."
        result.alternatives = [
            f"Consider a delivery window of {min(d.eta_minutes for d in safe)} minutes or more."
        ]
    if result.limitation:
        return result

    ranked: list[tuple[tuple[int, ...], Match]] = []
    required = {word.casefold() for p in people for word in p.term.split()}
    for store in stores.values():
        options = sorted(
            (d for d in timely if d.restaurant_id == store.id), key=lambda d: d.id
        )
        for count in [1, 2] if mode == "auto" else [2] if mode == "combo" else [1]:
            for meal in combinations(options, count):
                names = " ".join(d.name + " " + d.cuisine for d in meal).casefold()
                if not all(word in names for word in required):
                    continue
                q = basket_quote(
                    [(d, n) for d in meal],
                    store,
                    rules[store.rule_id],
                    data.coupons,
                    now,
                )
                if result.minimum_paise is None or q.total_paise < result.minimum_paise:
                    result.minimum_paise = q.total_paise
                base, extra = divmod(q.total_paise, n)
                shares = [base + int(i < extra) for i in range(n)]
                if any(
                    p.budget is not None and price > p.budget
                    for p, price in zip(people, shares, strict=True)
                ):
                    continue
                evaluations = [
                    score(meal, p, price, store.rating_tenths, recent, memory=memory)
                    for p, price in zip(people, shares, strict=True)
                ]
                scores = [sum(e[0].values()) for e in evaluations]
                points, normalized, reasons = evaluations[scores.index(min(scores))]
                match = Match(
                    dish_id=meal[0].id,
                    dish_ids=[d.id for d in meal],
                    names=[d.name for d in meal],
                    quote=q,
                    shares=shares,
                    score=min(scores),
                    points=points if n == 1 else {},
                    normalized=normalized if n == 1 else {},
                    reasons=reasons if n == 1 else [],
                    eta_minutes=max(d.eta_minutes for d in meal),
                    rating_tenths=store.rating_tenths,
                )
                key = (
                    -match.score,
                    -sum(scores),
                    q.total_paise,
                    match.eta_minutes,
                    *[d.id.int for d in meal],
                )
                ranked.append(((q.total_paise, *key) if cheapest else key, match))
    ranked.sort(key=lambda row: row[0])
    result.matches = [m for _, m in ranked[:3]]
    if not ranked:
        if result.minimum_paise is not None:
            result.limitation = "The final price exceeds the spending limit."
            result.alternatives = [
                "Try one dish instead of a combo."
                if mode == "combo"
                else "Consider a different dish or review your limit."
            ]
        elif required:
            result.limitation = "The requested food is unavailable with these restrictions and delivery time."
            result.alternatives = [
                "Remove the dish search to see other eligible meals."
            ]
        else:
            result.limitation = "No restaurant has two compatible dishes."
            result.alternatives = ["Try a single dish."]
    elif surprise is not None:
        result.matches = [result.matches[surprise % len(result.matches)]]
    return result
