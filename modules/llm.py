import os
import google.generativeai as genai
from google.api_core import exceptions
import pandas as pd
import json
import time

class LLMInterface:
    def __init__(self, api_key=None, model_name='gemini-2.0-flash-lite'):
        self.api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel(model_name)
        else:
            self.model = None

    def _generate_with_retry(self, prompt, generation_config=None, retries=3, initial_delay=2):
        """
        Helper method to generate content with retry logic for 429 errors.
        """
        delay = initial_delay
        for attempt in range(retries):
            try:
                return self.model.generate_content(
                    prompt, 
                    generation_config=generation_config
                )
            except exceptions.ResourceExhausted:
                if attempt < retries - 1:
                    time.sleep(delay)
                    delay *= 2  # Exponential backoff
                    continue
                else:
                    raise  # Re-raise the exception after last attempt
            except Exception as e:
                raise e # Re-raise other exceptions immediately

    def generate_pandas_code(self, df_summary, user_query):
        """
        Generates pandas code based on data summary and user query.
        """
        if not self.model:
            return None

        prompt = f"""
        You are an expert Data Scientist. Here is the context of a dataset:
        
        Dataset Summary:
        - Shape: {df_summary['rows']} rows, {df_summary['columns']} columns
        - Columns: {', '.join(df_summary['columns_list'])}
        - Data Types: {df_summary['dtypes']}
        - Sample Data (First 5 rows):
        {df_summary['head']}
        
        User Query: "{user_query}"
        
        Task: Provide ONLY the Python code using pandas to answer the user query. 
        Assume the dataframe is already loaded and named 'df'.
        The code should perform the necessary analysis and store the result in a variable named 'result'.
        Do not include any explanations, just the code blocks.
        If the result should be displayed, ensure it is in a format that can be printed or shown in a dataframe.
        
        Example Output:
        result = df.groupby('category')['sales'].sum()
        """
        
        try:
            response = self._generate_with_retry(
                prompt,
                generation_config={"response_mime_type": "text/plain"}
            )
            # Basic cleaning of the response to get only code
            code = response.text.strip()
            if code.startswith("```python"):
                code = code.split("```python")[1].split("```")[0].strip()
            elif code.startswith("```"):
                code = code.split("```")[1].split("```")[0].strip()
            return code
        except Exception as e:
            print(f"Error generating pandas code: {e}")
            return None

    def analyze_data_context(self, df_summary, user_query, result_context=None):
        """
        Generates insights or answers based on data context, user query, and optionally execution results.
        """
        if not self.model:
            return "AI credentials not configured."

        prompt = f"""
        You are an expert Data Scientist. Here is the context of a dataset:
        
        Dataset Summary:
        - Shape: {df_summary['rows']} rows, {df_summary['columns']} columns
        - Columns: {', '.join(df_summary['columns_list'])}
        - Data Types: {df_summary['dtypes']}
        - Sample Data:
        {df_summary['head']}
        
        User Query: "{user_query}"
        """

        if result_context is not None:
            prompt += f"\nBased on the analysis performed, the result is:\n{result_context}\n"
            prompt += "\nPlease provide a concise, insightful explanation of this result in response to the user's query."
        else:
            prompt += "\nPlease provide a concise, insightful answer or analysis based on this context."
        
        try:
            response = self._generate_with_retry(prompt)
            return response.text
        except exceptions.ResourceExhausted:
            return "Error: Quota exceeded. Please wait a moment or switch models."
        except Exception as e:
            return f"Error contacting Gemini: {e}"

    def run_pandas_query(self, df, query_description):
        """
        Internal tool for the agent to query the dataframe using pandas.
        """
        # This is a bit of a meta-step: we use the model itself to generate the code
        # but in an agentic workflow, this is a 'tool' the agent can call.
        df_summary = {
            "rows": df.shape[0],
            "columns": df.shape[1],
            "columns_list": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "head": df.head().to_markdown()
        }
        
        code = self.generate_pandas_code(df_summary, query_description)
        if not code:
            return "Failed to generate pandas code for this query."
        
        try:
            local_vars = {'df': df, 'pd': pd, 'result': None}
            exec(code, {}, local_vars)
            result = local_vars.get('result')
            return str(result)
        except Exception as e:
            return f"Error executing code: {e}"

    def query_with_agent(self, df, user_query):
        """
        Uses an agentic approach with function calling to answer user queries.
        """
        if not self.model:
            return "AI credentials not configured."

        # Define the tool
        def run_data_query(query_description: str):
            """
            Executes a pandas query on the loaded dataset to get specific information.
            Use this whenever you need to calculate, filter, or aggregate data from the user's dataset.
            """
            return self.run_pandas_query(df, query_description)

        # Re-initialize model with tools
        # We use a late binding here to ensure 'df' is available in the closure
        tools = [run_data_query]
        
        model_with_tools = genai.GenerativeModel(
            model_name=self.model.model_name,
            tools=tools
        )
        
        # Start a chat session with tool access
        chat = model_with_tools.start_chat(enable_automatic_function_calling=True)
        
        system_instruction = f"You are an expert Data Scientist. You have access to a dataset with columns: {df.columns.tolist()}. " \
                             "Use the 'run_data_query' tool to fetch any data or statistics you need to answer the user query accurately."
        
        try:
            response = chat.send_message(f"{system_instruction}\n\nUser Query: {user_query}")
            return response.text
        except Exception as e:
            return f"Agent Error: {e}"

    def suggest_plots(self, df_summary):
        """
        Suggests interesting plots based on dataset columns.
        """
        if not self.model:
            return []

        prompt = f"""
        Given the following dataset columns and types: {df_summary['dtypes']},
        suggest 3 pertinent visualizations using Plotly Express. 
        
        Return a list of objects with keys: 'title', 'type' (e.g. scatter, bar), 'columns' (list of relevant column names), and 'reason'.
        """
        
        try:
            # Note: For JSON output, we might want to avoid tool use here or keep it separate
            response = self._generate_with_retry(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            
            return json.loads(response.text)
        except Exception as e:
            print(f"Error parsing plot suggestions or API error: {e}")
            return []