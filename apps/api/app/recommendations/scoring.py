"""All ratios are exact until the final display allocation."""

import os
from fractions import Fraction as F
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..catalogue.models import Dish
from ..intent.models import SoftPreferences
from .memory import adjustment
from .models import FoodMemory, Preference

Weight = Annotated[int, Field(ge=0, le=100)]


class Weights(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    budget: Weight = 30
    preference: Weight = 25
    hunger: Weight = 15
    delivery: Weight = 15
    variety: Weight = 10
    rating: Weight = 5

    @model_validator(mode="after")
    def validate_total(self) -> Self:
        if sum(self.model_dump().values()) != 100:
            raise ValueError("Weights must sum to 100")
        return self


DEFAULT = Weights.model_validate_json(os.getenv("MATCH_WEIGHTS", "{}"))
HALF = F(1, 2)


def allocate(ratios: dict[str, F], weights: Weights) -> dict[str, int]:
    weighted = {k: ratios[k] * w for k, w in weights.model_dump().items()}
    points = {k: int(v) for k, v in weighted.items()}
    remainder = int(sum(weighted.values(), F(0)) + HALF) - sum(points.values())
    for k in sorted(points, key=lambda k: weighted[k] - points[k], reverse=True)[
        :remainder
    ]:
        points[k] += 1
    return points


def score(
    meal: tuple[Dish, ...],
    p: Preference,
    cost: int,
    rating: int | None,
    recent: set[str],
    weights: Weights = DEFAULT,
    memory: FoodMemory | None = None,
) -> tuple[dict[str, int], dict[str, float], list[str]]:
    soft = p.soft or SoftPreferences()
    eta = max(d.eta_minutes for d in meal)
    grams = sum(d.grams for d in meal)
    protein = sum(d.protein_g for d in meal)
    kcal = sum(d.kcal for d in meal)
    tastes: set[str] = {t for d in meal for t in d.tastes}
    wanted: set[str] = set(soft.tastes)
    if p.mood:
        wanted.add(p.mood.lower())
    if tastes & {"mild", "creamy", "savoury"}:
        tastes.add("comfort")
    if kcal <= 350:
        tastes.add("light")
    signals: dict[str, F] = {t: F(int(t in tastes)) for t in sorted(wanted)}
    if soft.cuisines:
        signals["cuisine"] = F(
            int(
                any(
                    d.cuisine.casefold() == c.casefold()
                    for d in meal
                    for c in soft.cuisines
                )
            )
        )
    if "high_protein" in soft.nutrition:
        signals["protein"] = min(F(1), F(protein, 25))
    if "low_calorie" in soft.nutrition:
        signals["calories"] = min(F(1), F(350, kcal))
    if soft.foods and not p.term:
        signals["food"] = F(
            sum(
                any(f.casefold() in d.name.casefold() for d in meal) for f in soft.foods
            ),
            len(soft.foods),
        )
    if p.term:
        signals["dish"] = F(1)
    level = 0 if grams < 200 else 1 if grams < 340 else 2
    sizes = ["low", "medium", "high"]
    target = p.hunger or soft.hunger
    variety = (
        F(sum(str(d.id) not in recent for d in meal), len(meal)) if recent else HALF
    )
    ratios = {
        "budget": HALF if p.budget is None else F(p.budget - cost, max(1, p.budget)),
        "preference": sum(signals.values(), F(0)) / len(signals) if signals else HALF,
        "hunger": 1 - F(abs(level - sizes.index(target)), 2) if target else HALF,
        "delivery": F(p.minutes - eta, p.minutes)
        if p.minutes
        else max(F(0), 1 - F(eta, 60)),
        "variety": variety,
        "rating": F(rating, 50) if rating is not None else HALF,
    }
    reasons = [
        f"{grams} g · {sizes[level]} portion",
        f"{eta} min estimated",
        f"{protein} g protein · {kcal} kcal",
    ]
    if memory:
        delta, details = adjustment(meal, memory)
        ratios["preference"] = max(F(0), min(F(1), ratios["preference"] + delta))
        reasons.extend(details)
    if p.budget is not None:
        left = p.budget - cost
        reasons.append(
            f"₹{left // 100}.{left % 100:02d} below limit" if left else "At your limit"
        )
    if target:
        reasons.append(f"Requested {target} hunger · {sizes[level]} portion")
    if wanted & tastes:
        reasons.append("Taste match · " + ", ".join(sorted(wanted & tastes)))
    if signals.get("cuisine"):
        reasons.append("Cuisine match · " + meal[0].cuisine)
    if rating is not None:
        reasons.append(f"Restaurant {rating / 10:.1f}/5")
    if recent:
        reasons.append(
            f"{sum(str(d.id) not in recent for d in meal)} of {len(meal)} dishes outside recent picks"
        )
    return allocate(ratios, weights), {k: float(v) for k, v in ratios.items()}, reasons
