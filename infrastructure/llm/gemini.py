import os
from google import genai
from google.genai import types
from google.api_core import exceptions
import pandas as pd
import json
import time
from typing import Optional, Dict, Any
from infrastructure.llm.base import LLMProvider

class LLMInterface(LLMProvider):
    def __init__(self, api_key=None, model_name='gemini-2.5-flash-lite'):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_name = model_name
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None

    def _generate_with_retry(self, prompt, config=None, retries=3, initial_delay=2):
        """
        Helper method to generate content with retry logic for 429 errors.
        """
        if not self.client:
            raise Exception("AI credentials not configured.")

        delay = initial_delay
        for attempt in range(retries):
            try:
                return self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=config
                )
            except exceptions.ResourceExhausted:
                if attempt < retries - 1:
                    time.sleep(delay)
                    delay *= 2  # Exponential backoff
                    continue
                else:
                    raise  # Re-raise the exception after last attempt
            except Exception as e:
                # Catch generic exceptions that might be related to quota or network
                if "429" in str(e) or "quota" in str(e).lower():
                     if attempt < retries - 1:
                        time.sleep(delay)
                        delay *= 2
                        continue
                raise e # Re-raise other exceptions immediately

    # --- LLMProvider Implementation ---
    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        config = types.GenerateContentConfig()
        if system_instruction:
            config.system_instruction = system_instruction
        response = self._generate_with_retry(prompt, config=config)
        return response.text

    def generate_json(self, prompt: str, system_instruction: Optional[str] = None) -> Dict[str, Any]:
        config = types.GenerateContentConfig(response_mime_type="application/json")
        if system_instruction:
            config.system_instruction = system_instruction
        response = self._generate_with_retry(prompt, config=config)
        return json.loads(response.text)

    # --- Original Methods maintained for backward compatibility ---
    def generate_pandas_code(self, df_summary, user_query):
        """
        Generates pandas code based on data summary and user query.
        """
        if not self.client:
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
                config=types.GenerateContentConfig(response_mime_type="text/plain")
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
        if not self.client:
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
        except Exception as e:
            if "quota" in str(e).lower():
                 return "Error: Quota exceeded. Please wait a moment or switch models."
            return f"Error contacting Gemini: {e}"

    def run_pandas_query(self, df, query_description):
        """
        Internal tool for the agent to query the dataframe using pandas.
        """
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
        
        from infrastructure.execution.sandbox import SandboxExecutor
        success, result, errors = SandboxExecutor.execute_code(code, df)
        if not success:
            return f"Code validation or execution failed: {', '.join(errors)}"
        return str(result)

    def query_with_agent(self, df, user_query):
        """
        Uses an agentic approach with function calling to answer user queries.
        Also detects if user wants graphs and generates them.
        Includes a verification step to ensure proper response formatting.
        Returns a dictionary with 'answer' and optionally 'figures' and 'graph_specs'.
        """
        if not self.client:
            return {"answer": "AI credentials not configured.", "figures": None, "graph_specs": None}

        # First, check if user wants a graph
        df_summary = {
            "rows": df.shape[0],
            "columns": df.shape[1],
            "columns_list": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "head": df.head().to_markdown()
        }
        
        graph_result = self.generate_graph_code(df_summary, user_query)
        
        # Define the tool
        def run_data_query(query_description: str):
            """
            Executes a pandas query on the loaded dataset to get specific information.
            Use this whenever you need to calculate, filter, or aggregate data from the user's dataset.
            
            Args:
                query_description: A description of the query to run.
            """
            return self.run_pandas_query(df, query_description)

        # Start a chat session with tool access
        try:
            chat = self.client.chats.create(
                model=self.model_name,
                config=types.GenerateContentConfig(
                    tools=[run_data_query],
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=False)
                )
            )
            
            system_instruction = f"You are an expert Data Scientist. You have access to a dataset with columns: {df.columns.tolist()}. " \
                                 "Use the 'run_data_query' tool to fetch any data or statistics you need to answer the user query accurately."
            
            # STEP 1: Execute the query with the agent
            response = chat.send_message(f"{system_instruction}\n\nUser Query: {user_query}")
            initial_answer = response.text
            
            # STEP 2: Execute graph generation if needed
            figures = None
            graph_specs = []
            graph_execution_status = "No graphs requested"
            
            if graph_result.get('needs_graph', False) and graph_result.get('code'):
                from infrastructure.execution.sandbox import SandboxExecutor
                success, figures, errors = SandboxExecutor.execute_code(graph_result['code'], df)
                if success:
                    graph_specs = graph_result.get('graphs', [])
                    if figures:
                        graph_titles = [spec.get('title', f'Graph {i+1}') for i, spec in enumerate(graph_specs)]
                        graph_execution_status = f"Successfully generated {len(figures)} graph(s): {', '.join(graph_titles)}"
                    else:
                        graph_execution_status = "Graph generation attempted but no figures produced"
                else:
                    graph_execution_status = f"Graph generation validation/execution failed: {', '.join(errors)}"
                    figures = None
            
            # STEP 3: Verification - Send results back to LLM for proper response formatting
            verification_prompt = f"""
            You just processed the following user query: "{user_query}"
            
            Here's what was accomplished:
            
            1. Data Analysis Result:
            {initial_answer}
            
            2. Graph Generation Status:
            {graph_execution_status}
            
            3. Graph Details:
            {json.dumps(graph_specs, indent=2) if graph_specs else "No graphs generated"}
            
            Task: Provide a clear, confident response to the user that:
            - Acknowledges what was successfully done (both analysis and visualization)
            - Presents the data insights clearly
            - If graphs were generated, mention them naturally (e.g., "I've created a bar chart showing...")
            - Be positive and confident about what was accomplished
            - DO NOT say you cannot do something if it was actually done
            - Keep the response concise and user-friendly
            
            Provide only the final response to the user, no meta-commentary.
            """
            
            # Get verified response
            verified_response = self._generate_with_retry(verification_prompt)
            final_answer = verified_response.text
            
            return {
                "answer": final_answer,
                "figures": figures,
                "graph_specs": graph_specs
            }
            
        except Exception as e:
            return {
                "answer": f"Agent Error: {e}",
                "figures": None,
                "graph_specs": None
            }

    def narrate_eda_report(self, report_markdown):
        """
        Takes the auto-generated EDA report (markdown of stats/tables) and asks
        the model to write an executive-summary narrative of the findings.
        """
        if not self.client:
            return "AI credentials not configured. Enter your Gemini API Key to generate a narrative."

        prompt = f"""
        You are a principal data scientist presenting findings to business stakeholders.
        Below are the computed statistics and data-quality diagnostics for a dataset:

        {report_markdown}

        Write a concise, authoritative executive summary in markdown using exactly these sections:

        **Overview** — 2-3 sentences on the dataset's scale, composition, and overall fitness for analysis.

        **Key Findings** — 3-5 bullet points covering the most decision-relevant patterns:
        notable distributions, dominant categories, and the strongest correlations. Quote exact
        column names and figures from the report.

        **Data Quality Risks** — bullets naming each material issue (missingness, duplicates,
        skew, constant/ID columns) and its concrete impact on analysis or modeling.

        **Recommended Next Steps** — a short, prioritized, actionable checklist for cleaning and
        preparing the data.

        Rules: Be specific and quantitative — reference the real numbers and column names provided.
        Never invent values not present in the report. Keep a professional, neutral tone with no
        filler, hedging, or emojis. Aim for tight, high-signal prose.
        """
        try:
            response = self._generate_with_retry(prompt)
            return response.text
        except Exception as e:
            if "quota" in str(e).lower():
                return "Error: Quota exceeded. Please wait a moment or switch models."
            return f"Error contacting Gemini: {e}"

    def suggest_plots(self, df_summary):
        """
        Suggests interesting plots based on dataset columns.
        """
        if not self.client:
            return []

        prompt = f"""
        Given the following dataset columns and types: {df_summary['dtypes']},
        suggest 3 pertinent visualizations using Plotly Express. 
        
        Return a list of objects with keys: 'title', 'type' (e.g. scatter, bar), 'columns' (list of relevant column names), and 'reason'.
        """
        
        try:
            # Note: response_mime_type works in config
            response = self._generate_with_retry(
                prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            
            return json.loads(response.text)
        except Exception as e:
            print(f"Error parsing plot suggestions or API error: {e}")
            return []

    def generate_graph_code(self, df_summary, user_query):
        """
        Determines if the user wants a graph and generates Plotly code with specifications.
        """
        if not self.client:
            return {'needs_graph': False, 'graphs': [], 'code': None}

        prompt = f"""
        You are an expert Data Scientist. Analyze the user's query to determine if they want a visualization/graph.
        
        Dataset Summary:
        - Shape: {df_summary['rows']} rows, {df_summary['columns']} columns
        - Columns: {', '.join(df_summary['columns_list'])}
        - Data Types: {df_summary['dtypes']}
        - Sample Data (First 5 rows):
        {df_summary['head']}
        
        User Query: "{user_query}"
        
        Task: Determine if the user wants a graph/visualization. If yes, provide specifications for ALL graphs needed.
        
        Return a JSON object with this structure:
        {{
            "needs_graph": true/false,
            "graphs": [
                {{
                    "title": "Graph title",
                    "plot_type": "scatter/line/bar/histogram/box/heatmap/pie",
                    "x_axis": "column_name_for_x",
                    "y_axis": "column_name_for_y",
                    "color": "optional_column_for_color_grouping",
                    "description": "Brief description of what this graph shows"
                }}
            ]
        }}
        
        Notes:
        - If user wants multiple graphs, include all in the "graphs" array
        - For histogram, only x_axis is needed
        - For pie charts, x_axis is labels, y_axis is values
        - Set needs_graph to false if the query is purely analytical without visualization
        - Use actual column names from the dataset
        """
        
        try:
            response = self._generate_with_retry(
                prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            
            result = json.loads(response.text)
            
            # If graphs are needed, generate the Plotly code
            if result.get('needs_graph', False) and result.get('graphs'):
                code_parts = []
                code_parts.append("import plotly.express as px")
                code_parts.append("import plotly.graph_objects as go")
                code_parts.append("from plotly.subplots import make_subplots")
                code_parts.append("")
                code_parts.append("figures = []")
                code_parts.append("")
                
                for i, graph in enumerate(result['graphs']):
                    plot_type = graph.get('plot_type', 'scatter')
                    x_axis = graph.get('x_axis')
                    y_axis = graph.get('y_axis')
                    color = graph.get('color')
                    title = graph.get('title', f'Graph {i+1}')
                    
                    # Generate appropriate Plotly code based on plot type
                    if plot_type == 'scatter':
                        if color:
                            code_parts.append(f"fig_{i} = px.scatter(df, x='{x_axis}', y='{y_axis}', color='{color}', title='{title}')")
                        else:
                            code_parts.append(f"fig_{i} = px.scatter(df, x='{x_axis}', y='{y_axis}', title='{title}')")
                    elif plot_type == 'line':
                        if color:
                            code_parts.append(f"fig_{i} = px.line(df, x='{x_axis}', y='{y_axis}', color='{color}', title='{title}')")
                        else:
                            code_parts.append(f"fig_{i} = px.line(df, x='{x_axis}', y='{y_axis}', title='{title}')")
                    elif plot_type == 'bar':
                        if color:
                            code_parts.append(f"fig_{i} = px.bar(df, x='{x_axis}', y='{y_axis}', color='{color}', title='{title}')")
                        else:
                            code_parts.append(f"fig_{i} = px.bar(df, x='{x_axis}', y='{y_axis}', title='{title}')")
                    elif plot_type == 'histogram':
                        if color:
                            code_parts.append(f"fig_{i} = px.histogram(df, x='{x_axis}', color='{color}', title='{title}')")
                        else:
                            code_parts.append(f"fig_{i} = px.histogram(df, x='{x_axis}', title='{title}')")
                    elif plot_type == 'box':
                        if color:
                            code_parts.append(f"fig_{i} = px.box(df, x='{x_axis}', y='{y_axis}', color='{color}', title='{title}')")
                        else:
                            code_parts.append(f"fig_{i} = px.box(df, x='{x_axis}', y='{y_axis}', title='{title}')")
                    elif plot_type == 'pie':
                        code_parts.append(f"fig_{i} = px.pie(df, names='{x_axis}', values='{y_axis}', title='{title}')")
                    elif plot_type == 'heatmap':
                        code_parts.append(f"fig_{i} = px.imshow(df.corr(), title='{title}', text_auto=True)")
                    
                    code_parts.append(f"figures.append(fig_{i})")
                    code_parts.append("")
                
                code_parts.append("result = figures")
                
                result['code'] = '\n'.join(code_parts)
            
            return result
            
        except Exception as e:
            print(f"Error generating graph code: {e}")
            return {'needs_graph': False, 'graphs': [], 'code': None}
