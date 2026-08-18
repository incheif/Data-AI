from typing import Optional, Dict, Any, List
from infrastructure.llm.base import LLMProvider
import json

class AIPlanner:
    """
    Intelligent query router.
    Classifies user queries into specific task intents based on query semantics
    and dataset metadata schema.
    """
    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider

    def plan(self, user_query: str, df_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Classifies query intent and extracts parameters/entities.
        """
        dtypes = df_profile.get("dtypes", {})
        columns_list = df_profile.get("columns_list", [])

        system_instruction = """
You are an AI Planner and Intent Router for DataAI, an intelligent data analytics workspace.
Your task is to analyze the user's query and the dataset metadata, then classify the user's intent into one of the following classes:

1. DATA_QUESTION: The user is asking a data question that requires querying, filtering, aggregating, or calculating values from the dataset (e.g., "what is the average sales?", "find top 5 products").
2. VISUALIZATION: The user explicitly wants to generate a single chart or graph (e.g., "plot price vs quantity", "show a bar chart of regional sales").
3. DASHBOARD: The user wants to create, modify, add to, or restructure a dashboard layout (e.g., "build a sales dashboard", "add profit margin to the dashboard", "remove the category chart").
4. EXPLORATION: The user wants to perform general exploratory analysis (e.g., "summarize this data", "run EDA on my dataset").
5. ML: The user wants to train a model, make a prediction, or evaluate a model (e.g., "train a model to predict churn", "run prediction on this test data").
6. GENERAL: General conversation, greeting, explaining capabilities, or other non-analytical requests (e.g., "hello", "what can you do?").

Your output must be a valid JSON object matching this schema:
{
  "intent": "DATA_QUESTION" | "VISUALIZATION" | "DASHBOARD" | "EXPLORATION" | "ML" | "GENERAL",
  "reasoning": "A concise explanation of the routing decision",
  "extracted_columns": ["col1", "col2"], // list of valid columns mentioned in query
  "parameters": {
     "chart_type": "scatter|line|bar|histogram|box|heatmap|pie" // if VISUALIZATION/DASHBOARD
  }
}
"""

        prompt = f"""
Dataset Schema details:
- Columns list: {', '.join(columns_list)}
- Column types: {json.dumps(dtypes)}

User Query: "{user_query}"

Analyze and classify the query. Match column names exactly to the dataset schema columns list if they are referenced.
"""
        try:
            plan_dict = self.llm_provider.generate_json(prompt, system_instruction=system_instruction)
            
            # Fallback/validation
            intent = plan_dict.get("intent", "GENERAL")
            if intent not in ["DATA_QUESTION", "VISUALIZATION", "DASHBOARD", "EXPLORATION", "ML", "GENERAL"]:
                plan_dict["intent"] = "GENERAL"
            
            # Ensure extracted columns exist in dataset schema
            extracted = plan_dict.get("extracted_columns", [])
            valid_extracted = [col for col in extracted if col in columns_list]
            plan_dict["extracted_columns"] = valid_extracted
            
            return plan_dict
        except Exception as e:
            # Safe fallback router
            return {
                "intent": "GENERAL",
                "reasoning": f"Fallback due to router exception: {str(e)}",
                "extracted_columns": [],
                "parameters": {}
            }
