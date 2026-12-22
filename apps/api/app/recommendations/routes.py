from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from starlette.concurrency import run_in_threadpool

from ..catalogue.routes import Data, Response, stores
from ..intent.models import SoftPreferences
from ..intent.provider import Provider, configured_provider
from ..intent.service import extract_intent
from .engine import rank
from .mess import compare
from .models import CompareRequest, Decision, Preference, Refinement, Search

router = APIRouter(prefix="/v1/recommendations", tags=["Meal recommendations"])
Adapter = Annotated[Provider | None, Depends(configured_provider)]


def tighten(old: int | None, new: int | None) -> int | None:
    return new if old is None else old if new is None else min(old, new)


class DietConflict(ValueError):
    pass


def merge(base: Preference, patch: Preference) -> Preference:
    diets = {base.diet, patch.diet} - {"any"}
    if "non-vegetarian" in diets and len(diets) > 1:
        raise DietConflict("Dietary preferences conflict. Check your previous diet.")
    soft = SoftPreferences.model_validate(
        {
            **(base.soft or SoftPreferences()).model_dump(),
            **(patch.soft or SoftPreferences()).model_dump(exclude_defaults=True),
        }
    )
    return Preference.model_validate(
        {
            "diet": "vegan" if "vegan" in diets else next(iter(diets), "any"),
            "allergens": list(dict.fromkeys(base.allergens + patch.allergens)),
            "excluded_foods": list(
                dict.fromkeys(base.excluded_foods + patch.excluded_foods)
            ),
            "minutes": tighten(base.minutes, patch.minutes),
            "budget": tighten(base.budget, patch.budget),
            "term": patch.term or base.term,
            "mood": patch.mood or base.mood,
            "hunger": patch.hunger or base.hunger,
            "soft": soft.model_dump(),
        }
    )


async def decide(
    body: Search,
    data: Data,
    provider: Adapter,
    *,
    cheapest: bool = False,
    surprise: bool = False,
) -> Response[Decision]:
    available = stores(data, body.campus_id)
    p = body.previous if isinstance(body, Refinement) else Preference()
    intent = await extract_intent(body.text, provider) if body.text else None
    try:
        p = merge(p, body.preferences)
        if intent:
            h, s = intent.hard_constraints, intent.soft_preferences
            if (
                intent.clarification_question
                or h.diet == "jain"
                or (h.group_size or 1) > 1
            ):
                reason = intent.clarification_question or (
                    "Cannot verify Jain meals."
                    if h.diet == "jain"
                    else "Use the group decision page to confirm each person's limits."
                )
                return Response(
                    data=Decision(preferences=p, intent=intent, limitation=reason)
                )
            p = merge(
                p,
                Preference(
                    diet=h.diet or "any",
                    minutes=h.max_delivery_minutes,
                    budget=h.budget_paise,
                    allergens=h.allergens,
                    excluded_foods=h.excluded_foods,
                    soft=s,
                    hunger=s.hunger or "",
                    term=" ".join(s.foods),
                ),
            )
    except DietConflict as exc:
        return Response(
            data=Decision(
                preferences=p,
                intent=intent,
                limitation=str(exc),
                alternatives=["Choose a meal compatible with the previous diet."],
            )
        )
    except ValueError as exc:
        raise HTTPException(422) from exc
    now = datetime.now(UTC)
    result = await run_in_threadpool(
        rank,
        data,
        available,
        [p],
        now,
        memory=body.memory,
        mode=body.mode,
        cheapest=cheapest,
        recent_ids=body.recent_ids,
        surprise=body.seed if surprise else None,
    )
    result.mess = compare(data, body, result, now)
    result.intent = intent
    return Response(data=result)


@router.post("")
async def recommendations(
    body: Search, data: Data, provider: Adapter
) -> Response[Decision]:
    return await decide(body, data, provider)


@router.post("/refine")
async def refine(body: Refinement, data: Data, provider: Adapter) -> Response[Decision]:
    return await decide(body, data, provider)


@router.post("/optimize")
async def optimize(body: Search, data: Data, provider: Adapter) -> Response[Decision]:
    return await decide(body, data, provider, cheapest=True)


@router.post("/surprise")
async def surprise_me(
    body: Search, data: Data, provider: Adapter
) -> Response[Decision]:
    return await decide(body, data, provider, surprise=True)


@router.post("/mess")
async def compare_mess(
    body: CompareRequest, data: Data, provider: Adapter
) -> Response[Decision]:
    return await decide(body, data, provider, cheapest=True)
