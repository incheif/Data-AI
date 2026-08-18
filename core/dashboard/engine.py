from typing import Dict, Any, List, Optional, Tuple
from infrastructure.llm.base import LLMProvider
import uuid
import json

class DashboardComponent:
    def __init__(
        self,
        id: str,
        type: str,  # "kpi" | "chart" | "table"
        title: str,
        dimensions: List[str],
        measures: List[str],
        aggregation: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        visualization_config: Optional[Dict[str, Any]] = None
    ):
        self.id = id
        self.type = type
        self.title = title
        self.dimensions = dimensions
        self.measures = measures
        self.aggregation = aggregation
        self.filters = filters or {}
        self.visualization_config = visualization_config or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "dimensions": self.dimensions,
            "measures": self.measures,
            "aggregation": self.aggregation,
            "filters": self.filters,
            "visualization_config": self.visualization_config
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DashboardComponent':
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            type=data.get("type", "chart"),
            title=data.get("title", "Metric Chart"),
            dimensions=data.get("dimensions", []),
            measures=data.get("measures", []),
            aggregation=data.get("aggregation"),
            filters=data.get("filters", {}),
            visualization_config=data.get("visualization_config", {})
        )

class Dashboard:
    def __init__(self, title: str = "My Dashboard", description: str = ""):
        self.title = title
        self.description = description
        self.components: Dict[str, DashboardComponent] = {}
        self.global_filters: Dict[str, Any] = {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "description": self.description,
            "components": {cid: comp.to_dict() for cid, comp in self.components.items()},
            "global_filters": self.global_filters
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Dashboard':
        dash = cls(
            title=data.get("title", "My Dashboard"),
            description=data.get("description", "")
        )
        dash.global_filters = data.get("global_filters", {})
        for cid, cdata in data.get("components", {}).items():
            dash.components[cid] = DashboardComponent.from_dict(cdata)
        return dash

class DashboardEditor:
    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider

    def generate_initial_dashboard(self, user_prompt: str, df_profile: Dict[str, Any]) -> Dashboard:
        """
        AI-generated initial dashboard layout based on profile schema.
        """
        system_instruction = """
You are a Lead Business Intelligence Architect at DataAI.
Given a dataset schema profile and a user's prompt, design a structured dashboard consisting of 3 to 5 relevant components.
Each component must represent a chart (bar, line, scatter, pie, heatmap), table, or KPI card.

Your output must be a valid JSON object matching this schema:
{
  "title": "Dashboard Title",
  "description": "Short description of dashboard content",
  "components": [
    {
      "type": "chart" | "kpi" | "table",
      "title": "Component Title",
      "dimensions": ["dimension_column"], 
      "measures": ["measure_column"], 
      "aggregation": "sum" | "mean" | "count" | "min" | "max",
      "visualization_config": {
         "chart_type": "bar" | "line" | "scatter" | "pie" | "heatmap" 
      }
    }
  ]
}
"""
        prompt = f"""
Dataset profile columns: {df_profile.get('columns_list', [])}
Numeric columns (measures): {df_profile.get('measures', [])}
Categorical columns (dimensions): {df_profile.get('dimensions', [])}
Time dimensions: {df_profile.get('time_dimensions', [])}

User Dashboard Objective: "{user_prompt}"
"""
        try:
            res_json = self.llm_provider.generate_json(prompt, system_instruction=system_instruction)
            dash = Dashboard(title=res_json.get("title", "My Dashboard"), description=res_json.get("description", ""))
            
            for index, comp_data in enumerate(res_json.get("components", [])):
                cid = f"comp_{index + 1}"
                comp_data["id"] = cid
                dash.components[cid] = DashboardComponent.from_dict(comp_data)
                
            return dash
        except Exception as e:
            # Fallback empty dashboard
            return Dashboard(title="Analytical Overview", description=f"Fallback dashboard due to builder error: {str(e)}")

    def edit_dashboard(self, user_command: str, dashboard: Dashboard, df_profile: Dict[str, Any]) -> Tuple[Dashboard, str]:
        """
        Modifies the dashboard state based on conversational commands.
        """
        system_instruction = """
You are a Business Intelligence Dashboard Editor.
Your task is to modify a structured dashboard object in response to a user's conversational command (e.g., adding/removing charts, editing types).

Current Dashboard State:
{current_dashboard_json}

Available Dataset Schema details:
- Columns: {columns_list}
- Measures: {measures}
- Dimensions: {dimensions}

User Edit Instruction: "{user_command}"

You must analyze the user command and return a structured JSON response identifying the edit action.
Your response must match this schema:
{
  "action": "ADD_COMPONENT" | "REMOVE_COMPONENT" | "UPDATE_COMPONENT" | "UPDATE_METADATA" | "NONE",
  "target_component_id": "the_id_of_the_component_to_remove_or_update" (if action is REMOVE_COMPONENT or UPDATE_COMPONENT),
  "component_data": { 
     "type": "chart" | "kpi" | "table",
     "title": "New/Updated Title",
     "dimensions": ["col1"],
     "measures": ["col2"],
     "aggregation": "sum" | "mean" | "count" | "min" | "max",
     "visualization_config": {
        "chart_type": "bar" | "line" | "scatter" | "pie" | "heatmap"
     }
  },
  "metadata": {
     "title": "New dashboard title",
     "description": "New dashboard description"
  },
  "explanation": "Brief explanation of the edit applied"
}
"""
        current_dash_json = json.dumps(dashboard.to_dict(), indent=2)
        formatted_sys = system_instruction.replace("{current_dashboard_json}", current_dash_json)\
                                          .replace("{columns_list}", str(df_profile.get("columns_list", [])))\
                                          .replace("{measures}", str(df_profile.get("measures", [])))\
                                          .replace("{dimensions}", str(df_profile.get("dimensions", [])))\
                                          .replace("{user_command}", user_command)

        prompt = f"Conversational request: {user_command}"
        
        try:
            edit_spec = self.llm_provider.generate_json(prompt, system_instruction=formatted_sys)
            action = edit_spec.get("action", "NONE")
            explanation = edit_spec.get("explanation", "No edits applied.")

            if action == "ADD_COMPONENT" and edit_spec.get("component_data"):
                new_comp = DashboardComponent.from_dict(edit_spec["component_data"])
                new_comp.id = f"comp_{len(dashboard.components) + 1}"
                dashboard.components[new_comp.id] = new_comp

            elif action == "REMOVE_COMPONENT":
                target_id = edit_spec.get("target_component_id")
                if target_id in dashboard.components:
                    del dashboard.components[target_id]
                else:
                    # search by matching title keywords
                    found = False
                    for cid, comp in list(dashboard.components.items()):
                        if target_id and (target_id.lower() in comp.title.lower() or comp.title.lower() in target_id.lower()):
                            del dashboard.components[cid]
                            found = True
                            break
                    if not found and target_id:
                        for cid in list(dashboard.components.keys()):
                            if target_id in cid:
                                del dashboard.components[cid]
                                break

            elif action == "UPDATE_COMPONENT" and edit_spec.get("component_data"):
                target_id = edit_spec.get("target_component_id")
                if target_id in dashboard.components:
                    current_comp = dashboard.components[target_id]
                    updated_data = edit_spec["component_data"]
                    
                    for key in ["type", "title", "dimensions", "measures", "aggregation"]:
                        if key in updated_data:
                            setattr(current_comp, key, updated_data[key])
                    if "visualization_config" in updated_data:
                        current_comp.visualization_config.update(updated_data["visualization_config"])

            elif action == "UPDATE_METADATA" and edit_spec.get("metadata"):
                meta = edit_spec["metadata"]
                if "title" in meta:
                    dashboard.title = meta["title"]
                if "description" in meta:
                    dashboard.description = meta["description"]

            return dashboard, explanation
            
        except Exception as e:
            return dashboard, f"Failed to edit dashboard: {str(e)}"
