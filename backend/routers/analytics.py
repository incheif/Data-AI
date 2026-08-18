from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
import pandas as pd
import os
import json
from typing import Dict, Any, Optional, List

from backend.routers.data import MemoryCache
from core.ai.planner import AIPlanner
from core.analytics.engine import AnalyticsEngine
from core.analytics.validator import ResultValidator
from core.visualization.validator import VisualizationValidator
from infrastructure.llm.gemini import LLMInterface
from infrastructure.observability.tracker import ExecutionTracker

router = APIRouter()

class QueryPayload(BaseModel):
    query: str
    file_id: Optional[str] = "active"

class SpecPayload(BaseModel):
    spec: Dict[str, Any]
    file_id: Optional[str] = "active"

@router.post("/query")
async def run_query(payload: QueryPayload, x_api_key: Optional[str] = Header(None)):
    print("DEBUG: analytics x_api_key =", repr(x_api_key))
    print("DEBUG: analytics env GEMINI_API_KEY =", repr(os.getenv("GEMINI_API_KEY")))
    x_api_key_clean = None if x_api_key in [None, "", "null", "undefined", "None"] else x_api_key
    api_key = x_api_key_clean or os.getenv("GEMINI_API_KEY")
    print("DEBUG: analytics resolved api_key =", api_key[:10] + "..." if api_key else "None")
    if not api_key:
        raise HTTPException(status_code=400, detail="Gemini API Key missing. Please set GEMINI_API_KEY environment variable or send X-API-KEY header.")

    df = MemoryCache.get_dataset(payload.file_id)
    if df is None:
        raise HTTPException(status_code=404, detail="No active dataset found. Please upload a file first.")

    # Init telemetry tracker
    tracker = ExecutionTracker()
    tracker.start_trace(payload.query)

    llm = LLMInterface(api_key=api_key)
    planner = AIPlanner(llm)

    # Step 1: Classify Query Routing Intent
    import time
    t0 = time.time()
    try:
        df_profile = {
            "columns_list": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict()
        }
        plan = planner.plan(payload.query, df_profile)
        intent = plan.get("intent", "GENERAL")
        tracker.intent = intent
        tracker.log_step("Classifying user query intent", status="SUCCESS", duration=time.time() - t0)
    except Exception as e:
        tracker.log_step("Classifying user query intent", status="FAILED", duration=time.time() - t0, error=str(e))
        tracker.end_trace(status="FAILED", error=str(e))
        return {"answer": f"Router failed: {e}", "trace": tracker.get_summary()}

    # Step 2: Execute code generation & querying based on intent
    t1 = time.time()
    if intent in ["DATA_QUESTION", "VISUALIZATION"]:
        try:
            # Run the agentic querying pipeline
            result = llm.query_with_agent(df, payload.query)
            tracker.log_step("Executing query inside AST Sandbox", status="SUCCESS", duration=time.time() - t1)
            
            # Serialize Plotly figures to Plotly JSON dictionaries for native React loading
            fig_data = None
            if result.get("figures"):
                # Extract first figure
                figs = result["figures"]
                if figs and len(figs) > 0:
                    fig_data = figs[0].to_plotly_json()
            
            tracker.end_trace(status="SUCCESS")
            return {
                "intent": intent,
                "answer": result.get("answer", "No response"),
                "chart": fig_data,
                "graph_specs": result.get("graph_specs", []),
                "trace": tracker.get_summary()
            }
        except Exception as e:
            tracker.log_step("Executing query inside AST Sandbox", status="FAILED", duration=time.time() - t1, error=str(e))
            tracker.end_trace(status="FAILED", error=str(e))
            return {"answer": f"Execution failed: {e}", "trace": tracker.get_summary()}
    else:
        # General dialogue response
        try:
            answer = llm.query_general(payload.query)
            tracker.log_step("General dialogue querying", status="SUCCESS", duration=time.time() - t1)
            tracker.end_trace(status="SUCCESS")
            return {
                "intent": intent,
                "answer": answer,
                "trace": tracker.get_summary()
            }
        except Exception as e:
            tracker.log_step("General dialogue querying", status="FAILED", duration=time.time() - t1, error=str(e))
            tracker.end_trace(status="FAILED", error=str(e))
            return {"answer": f"Dialogue failed: {e}", "trace": tracker.get_summary()}

@router.post("/spec")
async def run_spec(payload: SpecPayload):
    """
    Controlled structured specification endpoint.
    Runs analytical spec logic directly.
    """
    df = MemoryCache.get_dataset(payload.file_id)
    if df is None:
        raise HTTPException(status_code=404, detail="No active dataset found.")

    success, res_df, errors = AnalyticsEngine.execute_spec(df, payload.spec)
    if not success or res_df is None:
        return {"success": False, "errors": errors}

    # Validate output results
    val_success, val_errors = ResultValidator.validate_result(res_df)
    if not val_success:
        return {"success": False, "errors": val_errors}

    return {
        "success": True,
        "columns": res_df.columns.tolist(),
        "data": res_df.to_dict(orient="records")
    }
