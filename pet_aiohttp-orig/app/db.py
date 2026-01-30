import asyncpg
from app.config import DB_CONFIG

db = None

async def connect_db():
    global db
    db = await asyncpg.create_pool(**DB_CONFIG)

async def close_db():
    await db.close()
