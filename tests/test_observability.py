import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import time
from infrastructure.observability.tracker import ExecutionTracker

def test_observability_tracker():
    tracker = ExecutionTracker()
    
    # Start trace
    tracker.start_trace("How many sales in region A?", model="gemini-2.5-flash-lite")
    assert tracker.request == "How many sales in region A?"
    assert tracker.status == "SUCCESS"
    
    # Log some steps
    t0 = time.time()
    time.sleep(0.05)
    tracker.log_step("Understanding query", status="SUCCESS", duration=time.time() - t0)
    
    t1 = time.time()
    time.sleep(0.1)
    tracker.log_step("Running query inside sandbox", status="SUCCESS", duration=time.time() - t1)
    
    # End trace
    tracker.end_trace(status="SUCCESS")
    
    summary = tracker.get_summary()
    
    assert len(summary["steps"]) == 2
    assert summary["steps"][0]["step_name"] == "Understanding query"
    assert summary["steps"][0]["duration_ms"] >= 50
    assert summary["steps"][1]["step_name"] == "Running query inside sandbox"
    assert summary["steps"][1]["duration_ms"] >= 100
    assert summary["status"] == "SUCCESS"
    assert summary["duration_ms"] >= 150

    print("ExecutionTracker unit tests completed successfully!")

if __name__ == "__main__":
    test_observability_tracker()
