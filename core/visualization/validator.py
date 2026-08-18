import pandas as pd
from typing import List, Tuple, Optional

class VisualizationValidator:
    """
    Validates visualization specifications before rendering to prevent
    inappropriate chart selections, extreme cluttering, or browser freezes.
    """
    
    ALLOWED_CHART_TYPES = {'scatter', 'line', 'bar', 'histogram', 'box', 'heatmap', 'pie'}

    @staticmethod
    def validate_visual_spec(
        df: pd.DataFrame, 
        chart_type: str, 
        x_col: str, 
        y_col: Optional[str] = None, 
        color_col: Optional[str] = None,
        max_cardinality: int = 30
    ) -> Tuple[bool, List[str]]:
        """
        Validates visual specifications on a DataFrame.
        Returns:
            - is_valid: bool
            - errors: list of validation failure descriptions
        """
        errors = []

        # 1. Dataset check
        if df is None or df.empty:
            return False, ["Cannot generate visualization: dataset is empty."]

        # 2. Chart type check
        if chart_type not in VisualizationValidator.ALLOWED_CHART_TYPES:
            return False, [f"Unsupported chart type: '{chart_type}'."]

        columns = df.columns.tolist()

        # 3. Axis existence checks
        if x_col not in columns:
            errors.append(f"X-Axis column '{x_col}' does not exist in dataset.")
        
        if y_col and y_col not in columns:
            errors.append(f"Y-Axis column '{y_col}' does not exist in dataset.")
            
        if color_col and color_col not in columns:
            errors.append(f"Color grouping column '{color_col}' does not exist in dataset.")

        if errors:
            return False, errors

        # 4. Metric numeric check
        if y_col and chart_type in ['scatter', 'line', 'bar', 'box', 'pie']:
            if not pd.api.types.is_numeric_dtype(df[y_col]):
                errors.append(f"Y-Axis column '{y_col}' must be numeric for chart type '{chart_type}'.")
            elif df[y_col].isnull().all():
                errors.append(f"Y-Axis column '{y_col}' contains only missing (NaN) values.")

        # 5. Cardinality guardrail to prevent browser freeze and cluttered layout
        if chart_type in ['bar', 'pie']:
            unique_count = df[x_col].nunique()
            if unique_count > max_cardinality:
                errors.append(
                    f"X-Axis column '{x_col}' contains excessive unique categories ({unique_count}). "
                    f"A {chart_type} chart with more than {max_cardinality} categories is unreadable. "
                    f"Consider filtering for top values or selecting a different chart type."
                )

        # 6. Appropriate chart suggestions
        if chart_type == 'line':
            if y_col and not pd.api.types.is_numeric_dtype(df[y_col]):
                errors.append(f"Line chart requires a numeric Y-Axis. Column '{y_col}' is not numeric.")

        return len(errors) == 0, errors
