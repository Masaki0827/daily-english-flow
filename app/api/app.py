import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.api.routes.diary import router as diary_router
from app.graph.workflow import build_diary_workflow

@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        # Production: persist sessions in Postgres so they survive
        # cold starts/restarts on the hosting platform.
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            await checkpointer.setup()
            app.state.graph = build_diary_workflow(checkpointer)
            yield
    else:
        # Local development: no DATABASE_URL required.
        checkpointer = MemorySaver()
        app.state.graph = build_diary_workflow(checkpointer)
        yield

def create_app() -> FastAPI:
    app = FastAPI(
        title="Daily English Flow API",
        version="0.1.0",
        lifespan=lifespan,
    )

    allowed_origins = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(
        diary_router,
        prefix="/api/v1/diary-sessions",
        tags=["diary"],
    )

    return app


app = create_app()
