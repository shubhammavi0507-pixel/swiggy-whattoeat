"""Taste signals only. Explicit requirements remain in the eligibility filter."""

import re
from fractions import Fraction

from ..catalogue.models import Dish
from .models import FoodMemory


def dislikes(text: str, memory: FoodMemory) -> bool:
    return any(
        re.search(
            r"(?<!\w)" + re.escape(word.casefold()) + r"s?(?!\w)", text.casefold()
        )
        for word in memory.disliked
    )


def adjustment(
    meal: tuple[Dish, ...], memory: FoodMemory
) -> tuple[Fraction, list[str]]:
    cuisine = meal[0].cuisine
    weight = memory.cuisines.get(cuisine, 50)
    change = Fraction(weight - 50, 200)
    reasons = []
    if weight != 50:
        reasons.append(f"{cuisine} preference {weight}/100")
    votes = sum(memory.feedback.get(d.id, 0) for d in meal)
    if votes:
        change += Fraction(votes, 5 * len(meal))
        reasons.append("Liked previously" if votes > 0 else "Lowered by feedback")
    if any(dislikes(d.name, memory) for d in meal):
        change -= Fraction(2, 5)
        reasons.append("Name matches a disliked ingredient")
    return max(Fraction(-1, 2), min(Fraction(1, 2), change)), reasons
