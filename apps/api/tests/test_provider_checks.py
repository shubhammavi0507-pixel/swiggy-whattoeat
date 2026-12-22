"""Exercise staging checks without sending data or using provider credentials."""

import asyncio
import getpass

import check_providers
import httpx
import pytest
from app.catalogue.fixtures import fixtures
from app.intent.models import Evidence, Extraction
from app.intent.provider import Unavailable


class EvidenceProvider:
    async def extract(self, text: str) -> Extraction:
        return Extraction(facts=[Evidence(field="budget", span=text)])


def test_three_languages_and_no_silent_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(check_providers, "configured_provider", EvidenceProvider)
    asyncio.run(check_providers.gemini())

    class Offline:
        async def extract(self, text: str) -> Extraction:
            raise httpx.ReadTimeout("offline")

    monkeypatch.setattr(check_providers, "configured_provider", Offline)
    with pytest.raises(SystemExit, match="timeout"):
        asyncio.run(check_providers.gemini())


def test_staging_requires_hosted_data_and_email(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(check_providers, "provider", lambda: "https://example.invalid")
    monkeypatch.setattr(check_providers, "api_key", lambda: "")
    monkeypatch.setattr(check_providers, "catalogue", fixtures)
    monkeypatch.setenv("CATALOGUE_PROVIDER", "fixture")
    with pytest.raises(SystemExit, match="postgres"):
        check_providers.supabase()
    monkeypatch.setenv("CATALOGUE_PROVIDER", "postgres")
    enabled = False

    def settings(url: str, **kwargs: object) -> httpx.Response:
        assert url == "https://example.invalid/auth/v1/settings"
        return httpx.Response(200, json={"external": {"email": enabled}})

    monkeypatch.setattr(httpx, "get", settings)
    with pytest.raises(SystemExit, match="email"):
        check_providers.supabase()
    enabled = True
    check_providers.supabase()


def test_diagnostic_reports_only_status(monkeypatch: pytest.MonkeyPatch) -> None:
    class Denied:
        async def extract(self, text: str) -> Extraction:
            raise Unavailable(403, "private response")

    monkeypatch.setattr(check_providers, "configured_provider", Denied)
    with pytest.raises(SystemExit, match="HTTP 403") as error:
        asyncio.run(check_providers.gemini())
    assert "private response" not in str(error.value)


def test_interactive_check_isolates_settings(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import os

    monkeypatch.setenv("GEMINI_MODEL", "old")
    monkeypatch.setenv("INTENT_PROVIDER", "local")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(getpass, "getpass", lambda _: "temporary-test-value")
    check_providers.prompt_key()
    assert os.environ["GEMINI_MODEL"] == "gemini-3.1-flash-lite"
    assert os.environ["INTENT_PROVIDER"] == "gemini"
    assert "temporary-test-value" not in capsys.readouterr().out
