from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
import pandas as pd
import os
from typing import Dict, Any, Optional

from backend.routers.data import MemoryCache
from core.dashboard.engine import Dashboard, DashboardComponent, DashboardEditor
from infrastructure.sharing.sharing import SharingRepository
from infrastructure.reporting.exporter import ReportExporter
from infrastructure.llm.gemini import LLMInterface

router = APIRouter()

class GenerateDashboardPayload(BaseModel):
    prompt: str
    file_id: Optional[str] = "active"

class RefineDashboardPayload(BaseModel):
    query: str
    dashboard: Dict[str, Any]
    file_id: Optional[str] = "active"

class SaveDashboardPayload(BaseModel):
    dashboard: Dict[str, Any]
    file_id: Optional[str] = "active"

@router.post("/generate")
async def generate_dashboard(payload: GenerateDashboardPayload, x_api_key: Optional[str] = Header(None)):
    print("DEBUG: x_api_key header =", repr(x_api_key))
    print("DEBUG: env GEMINI_API_KEY =", repr(os.getenv("GEMINI_API_KEY")))
    x_api_key_clean = None if x_api_key in [None, "", "null", "undefined", "None"] else x_api_key
    api_key = x_api_key_clean or os.getenv("GEMINI_API_KEY")
    print("DEBUG: resolved api_key =", api_key[:10] + "..." if api_key else "None")
    if not api_key:
        raise HTTPException(status_code=400, detail="Gemini API Key missing.")

    df = MemoryCache.get_dataset(payload.file_id)
    if df is None:
        raise HTTPException(status_code=404, detail="No active dataset. Please upload a file first.")

    from core.data.profiler import DatasetProfiler
    profile = DatasetProfiler.profile_dataframe(df)
    
    llm = LLMInterface(api_key=api_key)
    editor = DashboardEditor(llm)
    
    dash = editor.generate_initial_dashboard(payload.prompt, profile)
    return dash.to_dict()

@router.post("/refine")
async def refine_dashboard(payload: RefineDashboardPayload, x_api_key: Optional[str] = Header(None)):
    x_api_key_clean = None if x_api_key in [None, "", "null", "undefined", "None"] else x_api_key
    api_key = x_api_key_clean or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=400, detail="Gemini API Key missing.")

    df = MemoryCache.get_dataset(payload.file_id)
    if df is None:
        raise HTTPException(status_code=404, detail="No active dataset.")

    from core.data.profiler import DatasetProfiler
    profile = DatasetProfiler.profile_dataframe(df)
    
    llm = LLMInterface(api_key=api_key)
    editor = DashboardEditor(llm)
    
    dash = Dashboard.from_dict(payload.dashboard)
    updated_dash, explanation = editor.edit_dashboard(payload.query, dash, profile)
    
    return {
        "dashboard": updated_dash.to_dict(),
        "explanation": explanation
    }

@router.post("/save")
async def save_dashboard(payload: SaveDashboardPayload):
    df = MemoryCache.get_dataset(payload.file_id)
    if df is None:
        raise HTTPException(status_code=404, detail="No active dataset.")
        
    repo = SharingRepository()
    dash_id = repo.save_dashboard(payload.dashboard, df, passcode=None, dataset_name="Shared Workspace")
    return {"dash_id": dash_id}

@router.get("/load/{dash_id}")
async def load_dashboard(dash_id: str):
    repo = SharingRepository()
    retrieved = repo.get_dashboard(dash_id)
    if not retrieved:
        raise HTTPException(status_code=404, detail="Shared Dashboard not found.")
        
    config, requires_password, df = retrieved
    # Re-cache this retrieved dataset as active for subsequent queries on the share link portal!
    MemoryCache.set_dataset(dash_id, df)
    
    return {
        "dashboard": config,
        "requires_password": requires_password,
        "dataset_preview": df.head(10).to_dict(orient="records"),
        "file_id": dash_id
    }
