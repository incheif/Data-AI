from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file in the project root
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Ensure backend root is in import search path for absolute imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Import routers
from backend.routers import auth, data, analytics, dashboard

app = FastAPI(
    title="DataAI API",
    description="High-performance analytical and database backend for DataAI workspace.",
    version="1.0.0"
)

# CORS setup for the Next.js client
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Replace with specific domains in production (e.g. localhost:3000)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(data.router, prefix="/api/data", tags=["Dataset Management"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Secure Analytics Engine"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard Sharing"])

@app.get("/")
async def root():
    return {"message": "Welcome to DataAI Server. System Operational."}
