from aiohttp import web
from app.db import connect_db, close_db
from app.routes.auth import routes as auth_routes
from app.routes.tasks import routes as task_routes
from app.middlewares.auth import auth_middleware
import os


async def on_startup(app):
    await connect_db()


async def on_cleanup(app):
    await close_db()


app = web.Application(middlewares=[auth_middleware])
    
app.add_routes(auth_routes)
app.add_routes(task_routes)

os.makedirs('uploads', exist_ok=True)
app['upload_dir'] = 'uploads'

app.on_startup.append(on_startup)
app.on_cleanup.append(on_cleanup)

web.run_app(app, host='localhost', port=8000)