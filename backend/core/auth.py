"""Firebase Bearer auth middleware. Dev mode: no Firebase config = open API."""

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.core.firebase_auth import firebase_enabled, verify_id_token

logger = logging.getLogger(__name__)

PUBLIC_EXACT = {"/", "/api/v1/health", "/api/v1/health/live"}
PUBLIC_PREFIXES = ("/docs", "/redoc", "/openapi.json")


def is_public_path(path: str) -> bool:
    if path in PUBLIC_EXACT:
        return True
    return any(path.startswith(p) for p in PUBLIC_PREFIXES)


class FirebaseAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.user_id = None
        request.state.user_email = None

        if not firebase_enabled() or is_public_path(request.url.path):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Sign in required. Send Authorization: Bearer <Firebase ID token>."},
            )

        token = auth_header[7:].strip()
        try:
            claims = verify_id_token(token)
            request.state.user_id = claims.get("uid")
            request.state.user_email = claims.get("email")
        except Exception as exc:
            logger.warning("Firebase token verification failed: %s", exc)
            detail = "Invalid or expired sign-in token. Please sign in again."
            msg = str(exc).lower()
            if "credentials" in msg or "certificate" in msg or "service account" in msg:
                detail = (
                    "Server cannot verify Firebase tokens. Set GOOGLE_APPLICATION_CREDENTIALS "
                    "to your Firebase service account JSON (see docs/FIREBASE_SETUP.md)."
                )
            return JSONResponse(status_code=401, content={"detail": detail})

        return await call_next(request)


def get_request_user_id(request: Request) -> str | None:
    return getattr(request.state, "user_id", None)
