from contextlib import asynccontextmanager

from fastapi import FastAPI

import models
from db_connect import Base, engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield

app = FastAPI(lifespan=lifespan)

@app.get('/health')
def health_check():
    return {"status" : "ok"}
