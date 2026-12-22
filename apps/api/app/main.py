from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .accounts.routes import router as accounts_router
from .catalogue.preview import router as previews
from .catalogue.routes import router as catalogue_router
from .catalogue.store import Unavailable
from .groups.routes import router as groups_router
from .health import router
from .intent.service import router as intent_router
from .recommendations.routes import router as recommendation_router

app = FastAPI(title="WhatToEat", version="0.1.0")
app.include_router(router)
app.include_router(accounts_router)
app.include_router(catalogue_router)
app.include_router(previews)
app.include_router(intent_router)
app.include_router(recommendation_router)
app.include_router(groups_router)


def problem(
    status: int, code: str, message: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        {"request_id": str(uuid4()), "error": {"code": code, "message": message}},
        status_code=status,
        headers=headers,
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return problem(
        exc.status_code, "HTTP_ERROR", "Request unavailable.", dict(exc.headers or {})
    )


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    return problem(422, "INVALID_INPUT", "Check your input.")


@app.exception_handler(Exception)
async def unexpected(request: Request, exc: Exception) -> JSONResponse:
    return problem(500, "INTERNAL_ERROR", "Something went wrong.")


@app.exception_handler(Unavailable)
async def catalogue_error(request: Request, exc: Unavailable) -> JSONResponse:
    return problem(503, "CATALOGUE_UNAVAILABLE", "Catalogue unavailable. Please retry.")
