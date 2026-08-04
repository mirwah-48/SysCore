"""SysCORE API - FastAPI application with routers."""

from fastapi import FastAPI

from api.routes import router as routes_router
from api.websocket import router as ws_router

app = FastAPI(
    title="SysCORE",
    version="1.0.0",
    description="Desktop system management application for Linux"
)

# Include routers
app.include_router(routes_router)
app.include_router(ws_router)
