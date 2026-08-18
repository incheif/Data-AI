import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from backend.main import app

def test_api_endpoints():
    client = TestClient(app)
    
    # 1. Test Root
    res = client.get("/")
    assert res.status_code == 200
    assert "Welcome to DataAI Server" in res.json()["message"]
    
    # 2. Test Auth registration fails on empty input/unsupported fields
    res = client.post("/api/auth/register", json={})
    assert res.status_code == 422  # validation error is expected
    
    # 3. Test Preview dataset fails when no file uploaded
    res = client.get("/api/data/preview")
    assert res.status_code == 404
    assert "no active dataset" in res.json()["detail"].lower()

    print("FastAPI Backend unit tests completed successfully!")

if __name__ == "__main__":
    test_api_endpoints()
