"""HTTP helpers shared by every Lambda: responses, body parsing, JWT auth, error handling."""
import base64
import functools
import json
import logging
import os
import time
from decimal import Decimal

import jwt

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

JWT_ALGORITHM = "HS256"
TOKEN_TTL_SECONDS = 8 * 3600


class ApiError(Exception):
    """Raised anywhere in a handler to return a clean 4xx response."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


class _Encoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return int(o) if o == o.to_integral_value() else float(o)
        if isinstance(o, (set, frozenset)):
            return sorted(o)
        return super().default(o)


_HEADERS = {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}


def respond(status, body):
    # CORS headers are added by API Gateway (see CorsConfiguration in template.yaml).
    return {"statusCode": status, "headers": _HEADERS, "body": json.dumps(body, cls=_Encoder)}


def parse_body(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8", errors="replace")
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        raise ApiError(400, "Request body must be valid JSON")
    if not isinstance(data, dict):
        raise ApiError(400, "Request body must be a JSON object")
    return data


def _secret():
    secret = os.environ.get("JWT_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET must be set and at least 32 characters long")
    return secret


def issue_token(user_id, email, name):
    now = int(time.time())
    claims = {"sub": user_id, "email": email, "name": name, "iat": now, "exp": now + TOKEN_TTL_SECONDS}
    return jwt.encode(claims, _secret(), algorithm=JWT_ALGORITHM)


def current_user(event):
    """Validate the Bearer token and return the caller's identity, or raise 401."""
    header = (event.get("headers") or {}).get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise ApiError(401, "Missing or malformed Authorization header")
    try:
        claims = jwt.decode(token, _secret(), algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub"]})
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "Session expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise ApiError(401, "Invalid token")
    return {"uid": claims["sub"], "email": claims.get("email"), "name": claims.get("name")}


def route(event, routes):
    handler = routes.get(event.get("routeKey"))
    if handler is None:
        raise ApiError(404, "Route not found")
    return handler(event)


def api(fn):
    """Wrap a Lambda handler: JSON responses, uniform error handling, request timing logs."""

    @functools.wraps(fn)
    def wrapper(event, context):
        started = time.time()
        status = 500
        try:
            result = fn(event, context)
            status, body = result if isinstance(result, tuple) else (200, result)
            return respond(status, body)
        except ApiError as exc:
            status = exc.status
            logger.warning("route=%s status=%s reason=%s", event.get("routeKey"), exc.status, exc.message)
            return respond(exc.status, {"error": exc.message})
        except Exception:  # noqa: BLE001 - last line of defence, never leak internals
            logger.exception("ERROR unhandled exception route=%s", event.get("routeKey"))
            return respond(500, {"error": "Internal server error"})
        finally:
            logger.info("route=%s status=%s duration_ms=%d", event.get("routeKey"), status,
                        (time.time() - started) * 1000)

    return wrapper
