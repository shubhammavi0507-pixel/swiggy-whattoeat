"""FastAPI Cloud entry point. Local development uses app.main directly."""

import os
from hmac import compare_digest

from app.main import app
from fastapi import Request, Response
from starlette.middleware.base import RequestResponseEndpoint

# These files are temporary on disposable cloud instances.
os.environ.setdefault("ACCOUNT_DB_PATH", "/tmp/whattoeat/accounts.db")
os.environ.setdefault("GROUP_DB_PATH", "/tmp/whattoeat/groups.db")


@app.middleware("http")
async def require_web_proxy(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    if request.url.path in {"/", "/v1/health/live"} and request.method in {
        "GET",
        "HEAD",
    }:
        if request.url.path == "/":
            return Response("WhatToEat API", media_type="text/plain")
        return await call_next(request)
    key = os.getenv("WTE_PROXY_SECRET", "")
    if len(key) < 32 or not key.isascii():
        return Response(status_code=503)
    supplied = request.headers.get("x-wte-proxy", "")
    if not supplied.isascii() or not compare_digest(supplied, key):
        return Response(status_code=403)
    return await call_next(request)
