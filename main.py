from contextlib import asynccontextmanager

from fastapi import FastAPI

import models
from category.controller import router as category_router
from condition.controller import router as condition_router
from db_connect import Base, engine
from goal.controller import router as goal_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(condition_router)
app.include_router(category_router)
app.include_router(goal_router)

@app.get('/health')
def health_check():
    return {"status" : "ok"}
