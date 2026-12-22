import asyncio
import os
import re
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends

from ..catalogue.routes import Response
from .models import Extraction, HardConstraints, Intent, IntentRequest, SoftPreferences
from .parser import LEFT, RIGHT, normalize, parse
from .provider import Gemini, Provider, RateLimited, Unavailable, configured_provider

router = APIRouter(prefix="/v1", tags=["Food intent"])
PRIVATE = re.compile(
    r"(?i)\S+@\S+|https?://\S+|(?:\+?\d[ .()-]*){9,}|\b(?:bearer|api[_ -]?key)\s*[:= ]\s*\S+|\b(?:room|roll no|student id)\s*[:#]?\s*[\w-]+"
)
INJECTION = re.compile(
    r"(?:ignore|disregard) (?:(?:all|the) )*(?:previous|prior|instructions)|system (?:prompt|message)|developer message|override .*instructions|<\/?(?:system|assistant)>",
    re.IGNORECASE,
)
FIELDS = {
    "budget": "budget_paise",
    "diet": "diet",
    "delivery_time": "max_delivery_minutes",
    "group_size": "group_size",
    "excluded_food": "excluded_foods",
    "allergen": "allergens",
    "taste": "tastes",
    "hunger": "hunger",
    "meal_type": "meal_type",
    "food": "foods",
    "cuisine": "cuisines",
    "nutrition": "nutrition",
}


def grounded(local: Intent, extraction: Extraction, text: str) -> Intent:
    """Check evidence in context. Only explicit new dish/cuisine search terms may extend the lexicon."""
    soft = local.soft_preferences.model_dump()
    hard = local.hard_constraints.model_dump()
    if not extraction.facts:
        raise ValueError("No evidence")
    for fact in extraction.facts:
        if fact.span not in text:
            raise ValueError("Missing evidence")
        field = FIELDS[fact.field]
        span = normalize(fact.span)
        if not re.search(LEFT + re.escape(span) + RIGHT, normalize(text)):
            raise ValueError("Partial token")
        fragment = parse(span)
        value = {
            **fragment.hard_constraints.model_dump(),
            **fragment.soft_preferences.model_dump(),
        }[field]
        expected = hard.get(field, soft.get(field))
        if value is None or value == []:
            # Allow a verbatim search phrase outside the local dictionary. It never
            # becomes a catalogue record, a numeric value, or a safety constraint.
            if (
                field not in ("foods", "cuisines")
                or local.clarification_question
                or hard["excluded_foods"]
                or hard["allergens"]
                or not re.fullmatch(
                    r"[a-z\u0900-\u0963][a-z\u0900-\u0963 -]{1,39}", span
                )
                or fragment.soft_preferences.model_dump(exclude_defaults=True)
                or fragment.hard_constraints.model_dump(exclude_defaults=True)
                or not re.search(
                    r"(?:craving|want|order|prefer|love|mujhe|मुझे)\s+"
                    + re.escape(span)
                    + RIGHT,
                    normalize(text),
                )
            ):
                raise ValueError("Unsupported evidence")
            if span not in soft[field]:
                soft[field].append(span)
        elif isinstance(value, list):
            if not isinstance(expected, list) or not set(value).issubset(expected):
                raise ValueError("Conflicting evidence")
        elif value != expected:
            raise ValueError("Conflicting evidence")
    return local.model_copy(
        update={
            "source": "gemini",
            "soft_preferences": SoftPreferences.model_validate(soft),
        }
    )


# Leave headroom for local ranking and the 18-second intent proxy.
APP_TIMEOUT = 15.0


async def extract_intent(
    text: str, provider: Provider | None, timeout: float = APP_TIMEOUT
) -> Intent:
    safe = PRIVATE.sub("[redacted]", text)
    if INJECTION.search(normalize(safe)):
        return Intent(
            hard_constraints=HardConstraints(),
            soft_preferences=SoftPreferences(),
            source="local",
            fallback_reason="unsafe_input",
            clarification_question="Could you restate just your food request?",
        )
    local = parse(safe)
    if provider is None:
        if os.getenv("INTENT_PROVIDER", "local") == "gemini":
            local.fallback_reason = "unconfigured"
        return local
    try:
        async with asyncio.timeout(timeout):
            evidence = await provider.extract(safe)
        return grounded(local, evidence, safe)
    except RateLimited:
        local.fallback_reason = "rate_limited"
    except (TimeoutError, httpx.TimeoutException):
        if isinstance(provider, Gemini):
            provider.pause()
        local.fallback_reason = "timeout"
    except (ValueError, TypeError):
        local.fallback_reason = "invalid_response"
    except (Unavailable, httpx.HTTPError, OSError):
        local.fallback_reason = "unavailable"
    return local


@router.post("/intent")
async def intent(
    body: IntentRequest,
    provider: Annotated[Provider | None, Depends(configured_provider)],
) -> Response[Intent]:
    return Response(data=await extract_intent(body.text, provider))
