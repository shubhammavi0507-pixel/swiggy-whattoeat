"""Compare one IST service window with the actual ranked delivery quote."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from ..catalogue.models import Catalogue, Window
from ..catalogue.routes import main_dish
from ..intent.models import SoftPreferences
from .memory import dislikes
from .models import CompareRequest, Comparison, Decision, MenuEntry, Search


def serving(w: Window, local: datetime) -> bool:
    return (
        w.weekday == local.isoweekday()
        and w.start_minute <= local.hour * 60 + local.minute < w.end_minute
    )


def compare(
    data: Catalogue, body: Search, result: Decision, now: datetime
) -> Comparison:
    local = now.astimezone(timezone(timedelta(hours=5, minutes=30)))
    windows = [w for w in data.mess_windows if w.campus_id == body.campus_id]
    selected = body.window_id if isinstance(body, CompareRequest) else None
    w = next(
        (w for w in windows if (w.id == selected if selected else serving(w, local))),
        None,
    )
    if selected and not w:
        raise HTTPException(404)
    if not w:
        return Comparison(
            active=False,
            personal=False,
            status="unknown",
            reason="No meal window is active. Check the mess schedule.",
        )
    personal = body.entry is not None and body.entry.window_id == w.id
    if selected and body.entry and not personal:
        raise HTTPException(422)
    active = serving(w, local)
    answer = Comparison(
        window_id=w.id,
        active=active,
        personal=personal,
        status="unknown",
        reason="No confirmed main dish for this window.",
    )
    if body.entry and personal:
        item = body.entry
    else:
        # Sides alone cannot stand in for a complete meal.
        main = main_dish(data, w)
        if not main:
            return answer
        item = MenuEntry(
            window_id=w.id,
            name=main.name,
            diet=main.diet,
            included=main.included,
            checked=True,
        )
    answer.dish = item.name
    if not item.checked or not item.included:
        answer.reason = (
            "Prepaid coverage or menu details are unconfirmed. Check with the mess."
        )
        return answer
    p = result.preferences
    soft = p.soft or SoftPreferences()
    if p.allergens or p.excluded_foods:
        answer.reason = "The mess cannot verify all ingredient restrictions."
        return answer
    if p.diet not in ("any", item.diet) and not (
        p.diet == "vegetarian" and item.diet == "vegan"
    ):
        answer.status = "alternative"
        answer.reason = "The main dish falls outside your diet."
        return answer
    missed = []
    if p.term and not all(t in item.name.casefold() for t in p.term.casefold().split()):
        missed.append("requested dish")
    if (
        soft.foods
        and not p.term
        and not all(t.casefold() in item.name.casefold() for t in soft.foods)
    ):
        missed.append("requested dish")
    if soft.meal_type and soft.meal_type != w.meal:
        missed.append("meal type")
    if body.memory and dislikes(" ".join([item.name, *item.ingredients]), body.memory):
        missed.append("disliked ingredient")
    tastes: set[str] = set(soft.tastes)
    if p.mood:
        tastes.add(p.mood.lower())
    if tastes and item.taste not in tastes:
        missed.append("taste")
    if soft.cuisines and (item.cuisine or "").casefold() not in {
        c.casefold() for c in soft.cuisines
    }:
        missed.append("cuisine")
    if (p.hunger or soft.hunger) and (p.hunger or soft.hunger) != item.portion:
        missed.append("portion")
    if soft.nutrition:
        missed.append("nutrition")
    cuisine_score = (
        next(
            (
                weight
                for c, weight in body.memory.cuisines.items()
                if c.casefold() == (item.cuisine or "").casefold()
            ),
            50,
        )
        if body.memory
        else 50
    )
    if cuisine_score < 50:
        missed.append("cuisine preference")
    if missed:
        answer.status = "alternative"
        answer.reason = "Not matched or unverified · " + ", ".join(missed) + "."
        return answer
    if not active:
        answer.status = "planned"
        answer.reason = "Fits your preferences on the schedule. Availability outside this window is unknown."
        return answer
    answer.status = "mess"
    answer.reason = "Eat at the mess. This prepaid meal fits your requirements."
    if cuisine_score > 50:
        answer.reason += " It matches a preferred cuisine."
    if result.matches:
        answer.additional_paise = result.matches[0].quote.total_paise
    return answer
