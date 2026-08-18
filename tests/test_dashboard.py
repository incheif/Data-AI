import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.dashboard.engine import Dashboard, DashboardComponent, DashboardEditor
from infrastructure.llm.base import LLMProvider
from typing import Optional, Dict, Any

class MockLLMProvider(LLMProvider):
    def __init__(self):
        self.response = {}

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        return ""

    def generate_json(self, prompt: str, system_instruction: Optional[str] = None) -> Dict[str, Any]:
        return self.response

def test_dashboard_creation_and_editing():
    mock_provider = MockLLMProvider()
    editor = DashboardEditor(mock_provider)
    
    # 1. Test Initial Generation
    mock_provider.response = {
        "title": "Sales Performance",
        "description": "Overview of regional sales and top product metrics",
        "components": [
            {
                "type": "kpi",
                "title": "Total Revenue",
                "dimensions": [],
                "measures": ["revenue"],
                "aggregation": "sum"
            },
            {
                "type": "chart",
                "title": "Sales by Region",
                "dimensions": ["region"],
                "measures": ["sales"],
                "aggregation": "sum",
                "visualization_config": {"chart_type": "bar"}
            }
        ]
    }
    
    profile = {
        "columns_list": ["region", "sales", "revenue"],
        "measures": ["sales", "revenue"],
        "dimensions": ["region"]
    }
    
    dash = editor.generate_initial_dashboard("build a sales dashboard", profile)
    
    assert dash.title == "Sales Performance"
    assert len(dash.components) == 2
    assert dash.components["comp_1"].type == "kpi"
    assert dash.components["comp_2"].type == "chart"
    assert dash.components["comp_2"].visualization_config["chart_type"] == "bar"

    # 2. Test edit action: ADD_COMPONENT
    mock_provider.response = {
        "action": "ADD_COMPONENT",
        "component_data": {
            "type": "chart",
            "title": "Monthly Profit Trends",
            "dimensions": ["month"],
            "measures": ["profit"],
            "aggregation": "mean",
            "visualization_config": {"chart_type": "line"}
        },
        "explanation": "Added Monthly Profit Trends line chart."
    }
    
    dash, expl = editor.edit_dashboard("add monthly profit line chart", dash, profile)
    assert len(dash.components) == 3
    assert "comp_3" in dash.components
    assert dash.components["comp_3"].title == "Monthly Profit Trends"
    assert dash.components["comp_3"].visualization_config["chart_type"] == "line"

    # 3. Test edit action: UPDATE_COMPONENT (change comp_2 bar to pie)
    mock_provider.response = {
        "action": "UPDATE_COMPONENT",
        "target_component_id": "comp_2",
        "component_data": {
            "visualization_config": {"chart_type": "pie"}
        },
        "explanation": "Updated Sales by Region chart from bar to pie."
    }
    
    dash, expl = editor.edit_dashboard("change Sales by Region to pie chart", dash, profile)
    assert len(dash.components) == 3
    assert dash.components["comp_2"].visualization_config["chart_type"] == "pie"

    # 4. Test edit action: REMOVE_COMPONENT (remove comp_1)
    mock_provider.response = {
        "action": "REMOVE_COMPONENT",
        "target_component_id": "comp_1",
        "explanation": "Removed Total Revenue KPI card."
    }
    
    dash, expl = editor.edit_dashboard("remove Total Revenue KPI card", dash, profile)
    assert len(dash.components) == 2
    assert "comp_1" not in dash.components

    print("Dashboard and Editor unit tests completed successfully!")

if __name__ == "__main__":
    test_dashboard_creation_and_editing()
