import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import USE_REAL_AI
from backend.db.database import init_db
from backend.routes.leads import router as leads_router

load_dotenv()

# ── Structured logging ──────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("leadflow")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    mode = "OpenAI" if USE_REAL_AI else "Local Simulation"
    logger.info("LeadFlow AI started — AI mode: %s", mode)
    yield
    logger.info("LeadFlow AI shutting down")


app = FastAPI(
    title="LeadFlow AI",
    description="AI-powered lead qualification and personalized outreach system",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leads_router, tags=["Leads"])

# Serve the frontend at root
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
