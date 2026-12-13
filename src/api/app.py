from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import auth
from src.api.routes import assistant, audit, dashboard, documents, evaluation, permissions, users
from src.api.routes import auth as auth_routes

app = FastAPI(title="SEKA API", version="1.0.0")

origins = [
    origin.strip()
    for origin in os.getenv("SEKA_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth_routes.router,
    dashboard.router,
    assistant.router,
    documents.router,
    permissions.router,
    users.router,
    audit.router,
    evaluation.router,
):
    app.include_router(router, prefix="/api")


@app.on_event("startup")
def startup() -> None:
    auth.ensure_demo_accounts()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "SEKA"}
