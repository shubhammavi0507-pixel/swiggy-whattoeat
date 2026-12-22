"""Opt-in staging smoke checks. Never print credentials, responses or exceptions."""

import asyncio
import os
import sys

import httpx
from app.accounts.auth import api_key, provider
from app.catalogue.store import Unavailable, catalogue
from app.intent.provider import configured_provider
from app.intent.service import extract_intent
from fastapi import HTTPException


async def gemini() -> None:
    model = configured_provider()
    if model is None:
        raise SystemExit("Set INTENT_PROVIDER=gemini, GEMINI_MODEL and GEMINI_API_KEY")
    for language, prompt, cap in (
        ("English", "Something filling under 80 rupees.", 7999),
        ("Hindi", "मुझे ₹१०० तक तीखा शाकाहारी खाना चाहिए, २० मिनट में", 10000),
        ("Hinglish", "Mere paas 100 rupaye hain, spicy veg khana chahiye.", 10000),
    ):
        result = await extract_intent(prompt, model)
        if result.source != "gemini" or result.hard_constraints.budget_paise != cap:
            raise SystemExit(
                f"{language} failed ({result.fallback_reason or 'budget'})"
            )
        print(f"{language} structured Gemini response and budget verified")


def supabase() -> None:
    url = provider()
    if not url or os.getenv("CATALOGUE_PROVIDER") != "postgres":
        raise SystemExit("Configure Supabase Auth and CATALOGUE_PROVIDER=postgres")

    response = httpx.get(
        url + "/auth/v1/settings", headers={"apikey": api_key()}, timeout=6
    )
    if not response.is_success or not response.json()["external"]["email"]:
        raise SystemExit("Check Auth settings and email provider")
    data = catalogue()
    if (len(data.campuses), len(data.restaurants), len(data.dishes)) != (3, 20, 200):
        raise SystemExit("Unexpected staging catalogue counts")
    print("Email Auth settings and restricted catalogue read verified")


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["gemini"]:
            asyncio.run(gemini())
        elif sys.argv[1:] == ["supabase"]:
            supabase()
        else:
            raise SystemExit("Choose gemini or supabase")
    except (
        Unavailable,
        HTTPException,
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
    ):
        raise SystemExit(
            "Provider check failed. Verify settings and connectivity."
        ) from None
