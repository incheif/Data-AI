import ast
import pandas as pd
from typing import List, Tuple, Any

class ASTValidator(ast.NodeVisitor):
    """
    Validates Python AST to prevent malicious code execution.
    Only allows safe libraries, functions, and attributes.
    """
    ALLOWED_MODULES = {
        'pandas', 'pd', 'numpy', 'np', 'plotly', 'px', 'go', 'datetime', 
        'plotly.express', 'plotly.graph_objects', 'plotly.subplots'
    }
    BANNED_BUILTINS = {
        'eval', 'exec', 'open', 'compile', '__import__', 'getattr', 'setattr', 
        'delattr', 'input', 'dir', 'globals', 'locals', 'system'
    }
    BANNED_ATTRIBUTES = {
        '__subclasses__', '__globals__', '__code__', '__init__', '__class__', 
        '__dict__', '__getattribute__', '__setattr__', 'system', 'popen', 'subprocess'
    }

    def __init__(self):
        self.errors = []

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            base_module = alias.name.split('.')[0]
            if base_module not in self.ALLOWED_MODULES:
                self.errors.append(f"Import of module '{alias.name}' is forbidden.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module:
            base_module = node.module.split('.')[0]
            if base_module not in self.ALLOWED_MODULES:
                self.errors.append(f"Import from module '{node.module}' is forbidden.")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        # Prevent builtins execution
        if isinstance(node.func, ast.Name):
            if node.func.id in self.BANNED_BUILTINS:
                self.errors.append(f"Call to builtin function '{node.func.id}' is forbidden.")
        
        # Prevent calling df.to_csv / to_excel with local filepaths
        if isinstance(node.func, ast.Attribute):
            if node.func.attr in ['to_csv', 'to_excel', 'to_json', 'to_feather', 'to_parquet', 'to_sql', 'to_html']:
                has_filepath = False
                if node.args:
                    first_arg = node.args[0]
                    # if it's a string, it represents a filepath
                    if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                        has_filepath = True
                for kw in node.keywords:
                    if kw.arg in ['path_or_buf', 'excel_writer', 'path']:
                        if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            has_filepath = True
                if has_filepath:
                    self.errors.append(f"Writing dataframe output to local filesystem path via '{node.func.attr}' is forbidden.")
                    
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        if node.attr in self.BANNED_ATTRIBUTES:
            self.errors.append(f"Access to attribute '{node.attr}' is forbidden.")
        self.generic_visit(node)

class SandboxExecutor:
    """
    Restricted execution environment for AI-generated pandas/plotly code.
    """
    @staticmethod
    def execute_code(code_str: str, df: pd.DataFrame) -> Tuple[bool, Any, List[str]]:
        """
        Executes code_str in a restricted environment.
        Returns:
            - success: bool
            - result: the computed result (or None)
            - errors: list of validation or execution error strings
        """
        # 1. Syntax check
        try:
            tree = ast.parse(code_str)
        except SyntaxError as se:
            return False, None, [f"Syntax Error: {str(se)}"]

        # 2. AST validation
        validator = ASTValidator()
        validator.visit(tree)
        if validator.errors:
            return False, None, validator.errors

        # 3. Restricted execution
        try:
            import pandas as pd
            import numpy as np
            import plotly.express as px
            import plotly.graph_objects as go
            from plotly.subplots import make_subplots
            
            # Setup local variables namespace
            local_vars = {
                'df': df,
                'pd': pd,
                'np': np,
                'px': px,
                'go': go,
                'make_subplots': make_subplots,
                'result': None,
                'figures': None
            }
            
            # Executing code in restricted globals/locals
            exec(code_str, {}, local_vars)
            
            # Retrieve output result
            result = local_vars.get('result')
            return True, result, []
        except Exception as e:
            return False, None, [f"Execution Error: {str(e)}"]
