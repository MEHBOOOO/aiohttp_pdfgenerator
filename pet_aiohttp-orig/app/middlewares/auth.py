import jwt
from aiohttp import web
from app.config import JWT_SECRET, JWT_ALGORITHM

@web.middleware
async def auth_middleware(request, handler):
    if request.path.startswith("/auth"):
        return await handler(request)

    token = request.headers.get("Authorization")
    if not token:
        return web.json_response({"error": "No token"}, status=401)

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        request["user_id"] = payload["user_id"]
    except jwt.ExpiredSignatureError:
        return web.json_response({"error": "Token is expired"}, status=401)
    except jwt.InvalidTokenError:
        return web.json_response({"error": "Invalid token"}, status=401)

    return await handler(request)
