"""SmartDocs — Main entrypoint.
Only responsibility: create the FastAPI app, attach the single api_router, define system endpoints.
All route prefixes and tags live in app/routes/api.py.
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config.config_manager import config_manager
from app.routes.api import api_router
from app.core.database import init_db


cfg     = config_manager.get_config()
app_cfg = cfg.get("app", {})
api_cfg = cfg.get("api", {})
srv_cfg = cfg.get("server", {})

# ── Lifespan (Startup/Shutdown) ────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLAlchemy DB and pgvector extension
    await init_db()
    yield
    print("Shutting down SmartDocs Phase 3 API...")

app = FastAPI(
    title=api_cfg.get("title", "SmartDocs API"),
    description=(
        "**SmartDocs — Phase 2, 3**\n\n"
        "- 📄 Phase 2: Document upload + LangChain RAG Q&A\n"
        "- 🗄️ Phase 3: pgvector PostgreSQL database\n\n"
        f"Version `{app_cfg.get('version', '1.0.0')}` · "
        f"Env `{app_cfg.get('environment', 'development')}`"
    ),
    version=app_cfg.get("version", "1.0.0"),
    docs_url=api_cfg.get("docs_url", "/docs"),
    redoc_url=api_cfg.get("redoc_url", "/redoc"),
    lifespan=lifespan,
)

# All routes registered in one place
app.include_router(api_router)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": app_cfg.get("name"), "version": app_cfg.get("version")}


@app.get("/", tags=["System"])
def root():
    port = srv_cfg.get("port", 8000)
    return {"message": f"SmartDocs Phase {app_cfg.get('phase', 3)}", "docs": f"http://localhost:{port}/docs"}


if __name__ == "__main__":
    uvicorn.run("main:app", host=str(srv_cfg.get("host", "0.0.0.0")),
                port=int(srv_cfg.get("port", 8000)), reload=bool(srv_cfg.get("reload", True)))
