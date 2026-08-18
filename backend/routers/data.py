from fastapi import APIRouter, UploadFile, File, HTTPException
import pandas as pd
import io
import uuid
from core.data.processor import DataProcessor
from core.data.profiler import DatasetProfiler
from typing import Dict, Any

router = APIRouter()

# Global memory cache mapping file IDs to pandas DataFrames
DATASETS_CACHE: Dict[str, pd.DataFrame] = {}

class MemoryCache:
    @staticmethod
    def set_dataset(file_id: str, df: pd.DataFrame):
        DATASETS_CACHE[file_id] = df
        DATASETS_CACHE["active"] = df

    @staticmethod
    def get_dataset(file_id: str = "active") -> pd.DataFrame:
        if file_id in DATASETS_CACHE:
            return DATASETS_CACHE[file_id]
        if "active" in DATASETS_CACHE:
            return DATASETS_CACHE["active"]
        return None

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Receives CSV/Excel uploads, parses the data, profiles statistics,
    and caches the active DataFrame payload.
    """
    contents = await file.read()
    processor = DataProcessor()
    
    # Load DataFrame
    try:
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        elif file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload CSV or Excel.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")

    file_id = str(uuid.uuid4())[:8]
    MemoryCache.set_dataset(file_id, df)
    
    # Calculate profile summary
    try:
        summary = processor.get_summary(df)
        profile = DatasetProfiler.profile_dataframe(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute dataset profile: {str(e)}")

    import numpy as np
    def clean_types(obj):
        if isinstance(obj, dict):
            return {k: clean_types(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [clean_types(x) for x in obj]
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return clean_types(obj.tolist())
        elif pd.isna(obj):
            return None
        return obj

    return {
        "file_id": file_id,
        "filename": file.filename,
        "summary": clean_types(summary),
        "profile": clean_types(profile)
    }

@router.get("/preview")
async def get_preview(file_id: str = "active", rows: int = 10):
    df = MemoryCache.get_dataset(file_id)
    if df is None:
        raise HTTPException(status_code=404, detail="No active dataset loaded. Please upload a file first.")
    
    import numpy as np
    def clean_types(obj):
        if isinstance(obj, dict):
            return {k: clean_types(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [clean_types(x) for x in obj]
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return clean_types(obj.tolist())
        elif pd.isna(obj):
            return None
        return obj

    # Return head as JSON records
    return clean_types(df.head(rows).to_dict(orient="records"))
