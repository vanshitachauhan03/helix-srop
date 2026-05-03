from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes_chat import router
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Helix SROP", version="0.1.0", lifespan=lifespan)
app.include_router(router)