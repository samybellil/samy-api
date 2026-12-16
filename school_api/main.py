"""FastAPI application entry point."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api import router
from .repository import SchoolRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    repository = SchoolRepository()
    repository.initialize()
    app.state.repository = repository
    yield


app = FastAPI(
    title="School Attendance API",
    description="Gestion des écoles, des étudiants et de leur présence selon un horaire hebdomadaire.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "school_api.main:app",
        host=os.getenv("SCHOOL_API_HOST", "127.0.0.1"),
        port=int(os.getenv("SCHOOL_API_PORT", "8000")),
        reload=False,
    )
