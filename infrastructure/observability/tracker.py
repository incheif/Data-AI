import time
from typing import Dict, Any, List, Optional

class ExecutionTracker:
    """
    Lightweight internal execution tracker for AI tasks.
    Tracks times, steps, errors, and metadata.
    """
    def __init__(self):
        self.request = ""
        self.intent = "GENERAL"
        self.start_time = 0.0
        self.end_time = 0.0
        self.steps = []
        self.status = "SUCCESS"
        self.error = None
        self.model = "gemini-2.5-flash-lite"
        self.token_usage = {}
        self.estimated_cost = 0.0

    def start_trace(self, request: str, model: str = "gemini-2.5-flash-lite"):
        self.request = request
        self.model = model
        self.start_time = time.time()
        self.steps = []
        self.status = "SUCCESS"
        self.error = None

    def log_step(self, step_name: str, status: str = "SUCCESS", duration: float = 0.0, error: str = None):
        self.steps.append({
            "step_name": step_name,
            "status": status,
            "duration_ms": round(duration * 1000, 2),
            "error": error
        })

    def end_trace(self, status: str = "SUCCESS", error: str = None):
        self.end_time = time.time()
        self.status = status
        self.error = error

    def get_summary(self) -> Dict[str, Any]:
        duration_sec = self.end_time - self.start_time if self.start_time else 0.0
        return {
            "request": self.request,
            "intent": self.intent,
            "model": self.model,
            "status": self.status,
            "duration_ms": round(duration_sec * 1000, 2),
            "error": self.error,
            "steps": self.steps,
            "token_usage": self.token_usage,
            "estimated_cost": self.estimated_cost
        }
