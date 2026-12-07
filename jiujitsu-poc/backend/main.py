"""Ponto de entrada ASGI: composição do app, ciclo de vida e frontend estático."""

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.controllers import register_controllers
from backend.db import init
from backend.http_handlers import configure_http
from backend.maintenance import maintenance_loop
from backend.models.migrations import upgrade, upgrade_final
from backend.seed_extra import configure_demo


@asynccontextmanager
async def lifespan(app):
    init(); upgrade(); upgrade_final(); configure_demo()
    task=asyncio.create_task(maintenance_loop()) if os.getenv("TATAME_MAINTENANCE")=="1" else None
    try: yield
    finally:
        if task:
            task.cancel()
            try: await task
            except asyncio.CancelledError: pass


app = FastAPI(title='Tatame | POC acadêmica', lifespan=lifespan)
configure_http(app)
register_controllers(app)

ROOT = Path(__file__).resolve().parent.parent / 'frontend'
app.mount('/static', StaticFiles(directory=ROOT), name='static')


@app.get('/')
def index(): return FileResponse(ROOT/'index.html')
