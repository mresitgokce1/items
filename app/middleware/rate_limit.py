from fastapi import status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.database.redis import get_redis

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in ("/docs", "/redoc", "/openapi.json", "/health"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"

        is_login = request.url.path.endswith("/login") and request.method == "POST"
        limit = settings.LOGIN_RATE_LIMIT_PER_MINUTE if is_login else settings.RATE_LIMIT_PER_MINUTE

        identifier = client_ip if is_login else client_ip
        endpoint_key = "login" if is_login else "general"
        redis_key = f"ratelimit:{identifier}:{endpoint_key}"

        try:
            redis = await get_redis()
            current = await redis.get(redis_key)
            if current and int(current) >= limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "success": False,
                        "error": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please try again later.",
                    },
                )

            pipe = redis.pipeline()
            pipe.incr(redis_key)
            pipe.expire(redis_key, 60)
            await pipe.execute()
        except Exception:
            pass

        return await call_next(request)
