"""FastAPI backend application entrypoint."""
import sys
from pathlib import Path

# Compatibility patch for Starlette 1.6+ with FastAPI
import starlette.routing
_orig_router_init = starlette.routing.Router.__init__
def _compat_router_init(self, *args, on_startup=None, on_shutdown=None, **kwargs):
    self.on_startup = on_startup or []
    self.on_shutdown = on_shutdown or []
    return _orig_router_init(self, *args, **kwargs)
starlette.routing.Router.__init__ = _compat_router_init

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from backend.routes.buyers import router as buyers_router
from backend.routes.catalog import router as catalog_router
from backend.routes.simulation import router as simulation_router
from backend.routes.dashboard import router as dashboard_router

app = FastAPI(
    title="AgentX AI Seller API",
    description="Lightweight backend for the IIT Bombay AgentX Challenge 2 multi-agent negotiation system.",
    version="1.0.0"
)

# Enable CORS for React frontend (Vite default is 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(buyers_router)
app.include_router(catalog_router)
app.include_router(simulation_router)
app.include_router(dashboard_router)


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "AgentX AI Seller Backend"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
