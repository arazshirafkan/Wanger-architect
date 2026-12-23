import hmac
import logging
import re
import secrets
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.background import BackgroundTask
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from wanger_architect.ai.routes import router as ai_router
from wanger_architect.api.auth_routes import router as auth_router
from wanger_architect.api.routes import router
from wanger_architect.bot.webhook import router as telegram_webhook_router
from wanger_architect.calculations.routes import router as calculations_router
from wanger_architect.core.alerts import notify_unhandled_error
from wanger_architect.core.config import get_settings
from wanger_architect.core.database import dispose_database
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.logging import configure_logging
from wanger_architect.core.redis import close_redis
from wanger_architect.documents.advanced import router as advanced_documents_router
from wanger_architect.documents.routes import router as documents_router
from wanger_architect.projects.routes import router as projects_router
from wanger_architect.subscriptions.routes import router as subscription_router
from wanger_architect.users.admin_routes import router as admin_router

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await close_redis()
    await dispose_database()


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_request_logger = logging.getLogger("wanger_architect.request")


@app.middleware("http")
async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = (
        supplied_id if _REQUEST_ID_PATTERN.fullmatch(supplied_id) else secrets.token_hex(16)
    )
    request.state.request_id = request_id
    started_at = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    _request_logger.info(
        "request completed request_id=%s method=%s path=%s status_code=%d duration_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        (time.perf_counter() - started_at) * 1000,
    )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-CSRF-Token"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def security_headers(
    _request: Request, call_next: RequestResponseEndpoint
) -> Response:
    proxy_secret = settings.pages_proxy_secret.get_secret_value()
    response: Response
    if (
        _request.url.path.startswith("/api/")
        and _request.url.path not in {"/api/v1/health", "/api/v1/ready"}
        and proxy_secret
    ):
        supplied_secret = _request.headers.get("X-Wanger-Proxy-Key", "")
        if not hmac.compare_digest(supplied_secret, proxy_secret):
            response = JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "trusted_proxy_required",
                        "message": "Trusted API gateway required",
                    }
                },
            )
        else:
            trusted_client_ip = _request.headers.get("X-Wanger-Client-IP")
            if trusted_client_ip:
                _request.state.trusted_client_ip = trusted_client_ip
            response = await call_next(_request)
    else:
        response = await call_next(_request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.app_env in {"staging", "production"}:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(ApplicationError)
async def application_error_handler(_: Request, exc: ApplicationError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "unknown")
    logging.getLogger(__name__).error(
        "Unhandled application error request_id=%s",
        request_id,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "An unexpected error occurred"}},
        background=BackgroundTask(
            notify_unhandled_error, request_id, request.method, exc
        ),
    )


app.include_router(router, prefix=settings.api_prefix)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(calculations_router, prefix=settings.api_prefix)
app.include_router(ai_router, prefix=settings.api_prefix)
app.include_router(projects_router, prefix=settings.api_prefix)
app.include_router(documents_router, prefix=settings.api_prefix)
app.include_router(advanced_documents_router, prefix=settings.api_prefix)
app.include_router(admin_router, prefix=settings.api_prefix)
app.include_router(subscription_router, prefix=settings.api_prefix)
app.include_router(telegram_webhook_router)
