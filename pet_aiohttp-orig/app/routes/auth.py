from aiohttp import web
import bcrypt
import jwt
from datetime import datetime, timedelta

import app.db as database
from app.config import JWT_SECRET, JWT_ALGORITHM

routes = web.RouteTableDef()

def create_token(user_id: int):
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=1)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

@routes.post("/auth/register")
async def register(request):
    data = await request.json()
    raw_password = data["password"].encode('utf-8')
    hashed_password = bcrypt.hashpw(raw_password, bcrypt.gensalt()).decode('utf-8')

    await database.db.execute(
        "INSERT INTO users (email, password) VALUES ($1, $2)",
        data["email"], hashed_password
    )
    return web.json_response({"status": "registered"})

@routes.post("/auth/login")
async def login(request):
    data = await request.json()

    user = await database.db.fetchrow(
        "SELECT * FROM users WHERE email=$1",
        data["email"]
    )

    if not user:
        return web.json_response({"error": "Invalid credentials"}, status=401)

    raw_password = data["password"].encode('utf-8')
    hashed_password_from_db = user["password"].encode('utf-8')

    if not bcrypt.checkpw(raw_password, hashed_password_from_db):
        return web.json_response({"error": "Invalid credentials"}, status=401)

    token = create_token(user["id"])
    return web.json_response({"token": token})
