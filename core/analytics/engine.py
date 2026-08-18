import pandas as pd
from typing import Dict, Any, Tuple, List, Optional

class AnalyticsEngine:
    """
    Controlled Analytics Engine.
    Executes structured analytical specifications deterministically and safely
    without generating arbitrary Python code.
    """
    
    ALLOWED_AGGREGATIONS = {'sum', 'mean', 'count', 'min', 'max', 'std', 'median'}

    @staticmethod
    def validate_spec(df: pd.DataFrame, spec: Dict[str, Any]) -> Tuple[bool, List[str]]:
        errors = []
        operation = spec.get("operation")
        if not operation:
            return False, ["Missing 'operation' in analytical specification."]
            
        if operation not in ["group_by", "filter_only", "aggregate_only", "describe", "correlation"]:
            return False, [f"Unsupported operation: '{operation}'."]

        columns = df.columns.tolist()

        # Dimension validation
        dimension = spec.get("dimension")
        if dimension and dimension not in columns:
            errors.append(f"Dimension column '{dimension}' does not exist in dataset.")

        # Metric validation
        metric = spec.get("metric")
        if metric:
            if metric not in columns:
                errors.append(f"Metric column '{metric}' does not exist in dataset.")
            else:
                agg = spec.get("aggregation")
                if agg in ["sum", "mean", "std", "median"] and not pd.api.types.is_numeric_dtype(df[metric]):
                    errors.append(f"Metric column '{metric}' must be numeric for aggregation '{agg}'.")

        # Aggregation validation
        agg = spec.get("aggregation")
        if agg and agg not in AnalyticsEngine.ALLOWED_AGGREGATIONS:
            errors.append(f"Unsupported aggregation: '{agg}'. Allowed: {list(AnalyticsEngine.ALLOWED_AGGREGATIONS)}")

        # Filter validation
        filters = spec.get("filters")
        if filters:
            if not isinstance(filters, dict) and not isinstance(filters, list):
                errors.append("'filters' must be a dictionary or a list of filter conditions.")
            else:
                filter_items = filters.items() if isinstance(filters, dict) else filters
                for item in filter_items:
                    if isinstance(filters, dict):
                        col, cond = item
                    else:
                        col = item.get("column")
                        cond = item
                        
                    if col not in columns:
                        errors.append(f"Filter column '{col}' does not exist in dataset.")

        return len(errors) == 0, errors

    @staticmethod
    def execute_spec(df: pd.DataFrame, spec: Dict[str, Any]) -> Tuple[bool, Optional[pd.DataFrame], List[str]]:
        is_valid, errors = AnalyticsEngine.validate_spec(df, spec)
        if not is_valid:
            return False, None, errors

        try:
            working_df = df.copy()

            # Apply Filters
            filters = spec.get("filters", {})
            if filters:
                if isinstance(filters, dict):
                    for col, val in filters.items():
                        if isinstance(val, dict):
                            op = val.get("op", "eq")
                            v = val.get("value")
                            if op == "eq":
                                working_df = working_df[working_df[col] == v]
                            elif op == "ne":
                                working_df = working_df[working_df[col] != v]
                            elif op == "gt":
                                working_df = working_df[working_df[col] > v]
                            elif op == "lt":
                                working_df = working_df[working_df[col] < v]
                            elif op == "gte":
                                working_df = working_df[working_df[col] >= v]
                            elif op == "lte":
                                working_df = working_df[working_df[col] <= v]
                        else:
                            working_df = working_df[working_df[col] == val]
                elif isinstance(filters, list):
                    for f in filters:
                        col = f.get("column")
                        op = f.get("op", "eq")
                        v = f.get("value")
                        if op == "eq":
                            working_df = working_df[working_df[col] == v]
                        elif op == "ne":
                            working_df = working_df[working_df[col] != v]
                        elif op == "gt":
                            working_df = working_df[working_df[col] > v]
                        elif op == "lt":
                            working_df = working_df[working_df[col] < v]
                        elif op == "gte":
                            working_df = working_df[working_df[col] >= v]
                        elif op == "lte":
                            working_df = working_df[working_df[col] <= v]

            # Execute Operations
            operation = spec.get("operation")
            dimension = spec.get("dimension")
            metric = spec.get("metric")
            agg = spec.get("aggregation")

            if operation == "group_by":
                if not dimension or not metric or not agg:
                    return False, None, ["operation 'group_by' requires 'dimension', 'metric', and 'aggregation'."]
                res = working_df.groupby(dimension)[metric].agg(agg).reset_index()
                return True, res, []

            elif operation == "aggregate_only":
                if not metric or not agg:
                    return False, None, ["operation 'aggregate_only' requires 'metric' and 'aggregation'."]
                val = working_df[metric].agg(agg)
                res = pd.DataFrame([{"Metric": metric, "Aggregation": agg, "Value": val}])
                return True, res, []

            elif operation == "filter_only":
                return True, working_df, []

            elif operation == "describe":
                col = spec.get("column")
                if not col:
                    return False, None, ["operation 'describe' requires 'column'."]
                res = working_df[col].describe().reset_index()
                return True, res, []

            elif operation == "correlation":
                col1 = spec.get("column1")
                col2 = spec.get("column2")
                if not col1 or not col2:
                    return False, None, ["operation 'correlation' requires 'column1' and 'column2'."]
                val = working_df[col1].corr(working_df[col2])
                res = pd.DataFrame([{"Column A": col1, "Column B": col2, "Correlation": round(val, 4)}])
                return True, res, []

            return False, None, [f"Unknown operation: '{operation}'"]

        except Exception as e:
            return False, None, [f"Analytical Execution Exception: {str(e)}"]
