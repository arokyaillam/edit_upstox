import os
import sys

# Add project root to sys.path to allow 'app' module import
# This must be done BEFORE importing from app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.wsgi import WSGIMiddleware
import logging
from app.dashboard import init_dashboard
from app.routers import auth, stream

from contextlib import asynccontextmanager
from app.core.service_manager import service_manager

# Configure Logging
class EndpointFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return "/dashboard/_dash-update-component" not in record.getMessage()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logging.getLogger("uvicorn.access").addFilter(EndpointFilter())
logger = logging.getLogger("MainApp")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 Application Starting...")
    logger.info("⚡ Auto-starting Signal Generator...")
    service_manager.start_signal_generator()
    yield
    # Shutdown
    logger.info("🛑 Application Shutting Down...")
    service_manager.stop_all()

# Initialize FastAPI
app = FastAPI(
    title="Whale Hunter HFT",
    description="High-Frequency Trading Dashboard & API",
    version="1.0.0",
    lifespan=lifespan
)

# Include Routers
app.include_router(auth.router)
app.include_router(stream.router)

# Initialize and Mount Dash App
dash_app = init_dashboard()
# Mount Dash as a sub-application
# Note: In newer Dash versions with FastAPI, we can just let Dash handle the server integration
# or use WSGIMiddleware if needed. init_dashboard already sets server=app.
# But typically we need to mount the underlying server.
# Let's use the standard mounting approach for Dash on FastAPI.
app.mount("/dashboard", WSGIMiddleware(dash_app.server))

# CORS Middleware (Allow all for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint to verify API is running."""
    return {
        "status": "online",
        "service": "Whale Hunter HFT",
        "endpoints": {
            "dashboard": "/dashboard/",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Server...")
    print("👉 Open Dashboard: http://localhost:8000/dashboard/")
    print("💡 For auto-reload, run: uv run uvicorn app.main:app --reload")

    # Run without reload to avoid subprocess path issues on Windows
    uvicorn.run(app, host="0.0.0.0", port=8000)
