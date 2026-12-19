import time
import threading
from collections import defaultdict, deque

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response, JSONResponse

from app.config import settings


class TenantIsolationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request.state.tenant_id = None
        response = await call_next(request)
        return response


# Pages use inline scripts and styles, so 'unsafe-inline' stays; everything else is locked to this site.
_CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; "
        "media-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-src https://www.google.com; "
        "base-uri 'self'; form-action 'self'; frame-ancestors 'none'")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        path = request.url.path
        if not path.startswith(("/api/docs", "/api/redoc", "/api/openapi")):
            response.headers["Content-Security-Policy"] = _CSP
        if settings.APP_ENV == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


# ── Per-IP rate limiting for credential endpoints (in-memory; one process) ──
# With several gunicorn workers each worker keeps its own window, so the effective
# limit is LIMIT x workers - still enough to stop password-guessing scripts.
_LIMITS = {
    "/api/v1/auth/login": (10, 60),              # 10 requests / 60 s
    "/api/v1/auth/signup": (5, 600),
    "/api/v1/auth/demo-login": (20, 60),
    "/api/v1/auth/forgot-password": (5, 600),
    "/api/v1/auth/reset-password": (10, 600),
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self._hits = defaultdict(deque)
        self._lock = threading.Lock()

    @staticmethod
    def _client_ip(request: Request) -> str:
        if settings.APP_ENV == "production":           # behind nginx
            xff = request.headers.get("x-forwarded-for")
            if xff:
                return xff.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next) -> Response:
        rule = _LIMITS.get(request.url.path) if request.method == "POST" else None
        if rule and not getattr(settings, "DISABLE_RATE_LIMIT", False):
            limit, window = rule
            key = (self._client_ip(request), request.url.path)
            now = time.monotonic()
            with self._lock:
                q = self._hits[key]
                while q and now - q[0] > window:
                    q.popleft()
                if len(q) >= limit:
                    retry = int(window - (now - q[0])) + 1
                    return JSONResponse(
                        status_code=429,
                        content={"detail": f"Too many requests. Try again in {retry} seconds."},
                        headers={"Retry-After": str(retry)},
                    )
                q.append(now)
        return await call_next(request)
