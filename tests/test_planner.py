import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.ai.planner import AIPlanner
from infrastructure.llm.base import LLMProvider
from typing import Optional, Dict, Any

class MockLLMProvider(LLMProvider):
    def __init__(self, mock_response: Dict[str, Any]):
        self.mock_response = mock_response

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        return ""

    def generate_json(self, prompt: str, system_instruction: Optional[str] = None) -> Dict[str, Any]:
        return self.mock_response

def test_planner_routing():
    mock_out = {
        "intent": "VISUALIZATION",
        "reasoning": "User wants a bar chart of sales by city",
        "extracted_columns": ["sales", "city", "fake_col"],
        "parameters": {"chart_type": "bar"}
    }
    
    mock_provider = MockLLMProvider(mock_out)
    planner = AIPlanner(mock_provider)
    
    profile = {
        "columns_list": ["sales", "city", "customer_id"],
        "dtypes": {"sales": "float64", "city": "object", "customer_id": "int64"}
    }
    
    result = planner.plan("Show me sales by city", profile)
    
    # Assert intent is parsed
    assert result["intent"] == "VISUALIZATION"
    
    # Assert hallucinated column 'fake_col' is filtered out by validation
    assert "sales" in result["extracted_columns"]
    assert "city" in result["extracted_columns"]
    assert "fake_col" not in result["extracted_columns"]
    
    print("AIPlanner unit test completed successfully!")

if __name__ == "__main__":
    test_planner_routing()
