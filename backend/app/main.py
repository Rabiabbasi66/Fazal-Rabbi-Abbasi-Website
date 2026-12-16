import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders

from app.config import CANONICAL_FRONTEND_ORIGIN, DEVELOPMENT_ORIGINS, settings
from app.database import close_mongo_connection, connect_to_mongo, ping_database
from app.routes import (
    auth_router,
    chat_router,
    contact_router,
    projects_router,
    services_router,
    skills_router,
)
from app.utils.rate_limit import ensure_rate_limit_indexes

logger = logging.getLogger(__name__)

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def get_cors_origins() -> list[str]:
    """Production allows only the canonical site; localhost is development-only."""
    origin_override = (settings.CORS_ORIGINS or "").strip()
    if origin_override:
        return [origin.strip().rstrip("/") for origin in origin_override.split(",") if origin.strip()]
    origins = [CANONICAL_FRONTEND_ORIGIN]
    if settings.ENVIRONMENT.lower() in {"development", "dev", "local"} or settings.DEBUG:
        origins = origins + DEVELOPMENT_ORIGINS
    return origins


class SecurityHeadersMiddleware:
    """Pure ASGI middleware so streaming SSE responses are never buffered."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    if name not in headers:
                        headers[name] = value
            await send(message)

        await self.app(scope, receive, send_with_headers)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting API")
    await connect_to_mongo()
    await ensure_rate_limit_indexes()
    yield
    await close_mongo_connection()
    logger.info("Stopping API")


is_debug = settings.DEBUG
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if is_debug else None,
    redoc_url=None,
    openapi_url="/openapi.json" if is_debug else None,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        errors.append(
            {
                "loc": list(error.get("loc", [])),
                "msg": error.get("msg", "Invalid value"),
                "type": error.get("type", "value_error"),
            }
        )
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled error on %s: %s", request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on our side. Please try again later."},
    )


# CORS must wrap route errors; security headers are added outermost below.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Accept", "Authorization", "Content-Type"],
)
app.add_middleware(SecurityHeadersMiddleware)


@app.get("/")
async def root():
    return {"message": "Welcome to Portfolio API", "version": settings.APP_VERSION}


@app.get("/api")
async def api_root():
    return {"status": "ok", "message": "API is working"}


@app.get("/health")
async def health():
    database_up = await ping_database(timeout=3.0)
    if not database_up:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "database": "unavailable"},
            headers={"Cache-Control": "no-store"},
        )
    return JSONResponse(
        status_code=200,
        content={"status": "healthy", "database": "connected"},
        headers={"Cache-Control": "no-store"},
    )


app.include_router(auth_router)
app.include_router(contact_router)
app.include_router(projects_router)
app.include_router(skills_router)
app.include_router(services_router)
app.include_router(chat_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
