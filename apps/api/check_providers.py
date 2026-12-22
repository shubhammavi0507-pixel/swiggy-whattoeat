"""Opt-in staging smoke checks. Never print credentials, responses or exceptions."""

import asyncio
import getpass
import os
import sys
import warnings
from time import monotonic

import httpx
from app.accounts.auth import api_key, provider
from app.catalogue.store import Unavailable, catalogue
from app.intent.models import Extraction
from app.intent.provider import (
    DEFAULT_MODEL,
    HTTP_TIMEOUT,
    Provider,
    configured_provider,
)
from app.intent.provider import Unavailable as GeminiError
from app.intent.service import APP_TIMEOUT, extract_intent
from fastapi import HTTPException


class Diagnostic:
    def __init__(self, model: Provider) -> None:
        self.model = model
        self.detail = ""

    async def extract(self, text: str) -> Extraction:
        try:
            return await self.model.extract(text)
        except GeminiError as exc:
            if exc.args and isinstance(exc.args[0], int):
                self.detail = f"HTTP {exc.args[0]}"
            raise
        except httpx.HTTPError as exc:
            self.detail = type(exc).__name__
            raise


async def gemini() -> None:
    model = configured_provider()
    if model is None:
        raise SystemExit("Set INTENT_PROVIDER=gemini, GEMINI_MODEL and GEMINI_API_KEY")
    print("Checking structured food extraction. Each language has a 45s deadline.")
    for language, prompt, cap in (
        ("English", "Something filling under 80 rupees.", 7999),
        ("Hindi", "मुझे ₹१०० तक तीखा शाकाहारी खाना चाहिए, २० मिनट में", 10000),
        ("Hinglish", "Mere paas 100 rupaye hain, spicy veg khana chahiye.", 10000),
    ):
        check = Diagnostic(model)
        start = monotonic()
        result = await extract_intent(prompt, check, timeout=HTTP_TIMEOUT)
        elapsed = monotonic() - start
        if result.source != "gemini" or result.hard_constraints.budget_paise != cap:
            if check.detail == "HTTP 503":
                print(
                    "Gemini generation is temporarily unavailable. Local meal recommendations remain available. Check again later."
                )
            raise SystemExit(
                f"{language} failed ({result.fallback_reason or 'budget'}) after {elapsed:.1f}s {check.detail}".rstrip()
            )
        print(
            f"{language} structured Gemini response and budget verified in {elapsed:.1f}s"
        )
        if elapsed >= APP_TIMEOUT:
            print("Slower than the app deadline. The app would use local rules.")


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


def prompt_key() -> None:
    # Refuse getpass fallback if the terminal cannot disable echo.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            key = getpass.getpass("Gemini API key (hidden): ").strip()
        except (getpass.GetPassWarning, EOFError):
            raise SystemExit("Run this check in an interactive terminal.") from None
    if not key or any(char.isspace() for char in key) or "=" in key:
        raise SystemExit("Enter only the API key.")
    os.environ.update(
        INTENT_PROVIDER="gemini", GEMINI_MODEL=DEFAULT_MODEL, GEMINI_API_KEY=key
    )
    print(f"Testing {DEFAULT_MODEL} with a temporary key. No files changed.")


if __name__ == "__main__":
    try:
        if sys.argv[1:] in (["gemini"], ["gemini", "--prompt-key"]):
            if "--prompt-key" in sys.argv:
                prompt_key()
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
