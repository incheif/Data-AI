import sqlite3
import json
import os
import uuid
import pandas as pd
from typing import Dict, Any, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "dataai.db")

def init_db():
    """Initializes the SQLite database schema if it doesn't exist."""
    db_dir = os.path.dirname(DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shared_dashboards (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            config TEXT NOT NULL,
            passcode TEXT,
            dataset_name TEXT,
            dataset_data TEXT
        )
    """)
    conn.commit()
    conn.close()

class SharingRepository:
    """
    Manages persistence of dashboard configurations, associated dataset data,
    and access control checks in SQLite.
    """
    def __init__(self):
        init_db()

    def save_dashboard(
        self, 
        config_dict: Dict[str, Any], 
        df: pd.DataFrame,
        passcode: Optional[str] = None, 
        dataset_name: str = ""
    ) -> str:
        """
        Saves a dashboard configuration and dataset to the database.
        Returns the generated unique share UUID.
        """
        dash_id = str(uuid.uuid4())
        title = config_dict.get("title", "My Dashboard")
        description = config_dict.get("description", "")
        config_json = json.dumps(config_dict)
        
        # Serialize dataset to JSON string
        dataset_json = df.to_json(orient='split')
        
        # Clean passcode
        clean_passcode = passcode.strip() if passcode and passcode.strip() else None

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO shared_dashboards (id, title, description, config, passcode, dataset_name, dataset_data) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (dash_id, title, description, config_json, clean_passcode, dataset_name, dataset_json)
        )
        conn.commit()
        conn.close()
        return dash_id

    def get_dashboard(self, dash_id: str) -> Optional[Tuple[Dict[str, Any], bool, pd.DataFrame]]:
        """
        Retrieves a dashboard configuration and associated DataFrame.
        Returns:
            Tuple: (config_dict, requires_password, df) or None
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT config, passcode, dataset_data FROM shared_dashboards WHERE id = ?", (dash_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            config_dict = json.loads(row[0])
            has_password = row[1] is not None
            try:
                from io import StringIO
                df = pd.read_json(StringIO(row[2]), orient='split')
            except Exception:
                df = pd.DataFrame()
            return config_dict, has_password, df
        return None

    def verify_passcode(self, dash_id: str, input_passcode: str) -> bool:
        """
        Verifies if the provided passcode is correct for a password-protected dashboard.
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT passcode FROM shared_dashboards WHERE id = ?", (dash_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            stored_passcode = row[0]
            if stored_passcode is None:
                return True
            return stored_passcode == input_passcode
        return False
