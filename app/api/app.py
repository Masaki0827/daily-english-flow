import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import MemorySaver

from app.api.routes.diary import router as diary_router
from app.graph.workflow import build_diary_workflow

@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    checkpointer = MemorySaver()  # 本番はPostgres等の永続チェックポインタに差し替え
    app.state.graph = build_diary_workflow(checkpointer)
    yield

def create_app() -> FastAPI:
    app = FastAPI(
        title="Daily English Flow API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],    # default frontend origin for development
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
