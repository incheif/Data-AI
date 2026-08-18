import pandas as pd
import numpy as np
from typing import List, Tuple, Optional

class ResultValidator:
    """
    Evaluates computed analytical results against quality and schema correctness rules.
    Acts as the final safeguard before results reach the user interface.
    """
    @staticmethod
    def validate_result(
        result_df: pd.DataFrame, 
        expected_columns: Optional[List[str]] = None,
        allow_empty: bool = False
    ) -> Tuple[bool, List[str]]:
        """
        Validates a result DataFrame.
        Returns:
            - is_valid: bool
            - errors: list of validation failure descriptions
        """
        errors = []

        # 1. Type validation
        if not isinstance(result_df, pd.DataFrame):
            return False, ["Result is not a valid pandas DataFrame."]

        # 2. Emptiness check
        if result_df.empty:
            if not allow_empty:
                errors.append("Result is unexpectedly empty.")
            return len(errors) == 0, errors

        # 3. Schema correctness check
        if expected_columns:
            actual_columns = result_df.columns.tolist()
            for col in expected_columns:
                if col not in actual_columns:
                    errors.append(f"Expected column '{col}' is missing from the results.")

        # 4. Null / Infinite values check
        for col in result_df.columns:
            # If the entire column consists of NaN / null, it's likely a calculation error
            if result_df[col].isnull().all() and len(result_df) > 0:
                errors.append(f"Column '{col}' consists entirely of missing (NaN) values.")
            
            # Check for infinite values in numeric columns
            if pd.api.types.is_numeric_dtype(result_df[col]):
                if np.isinf(result_df[col]).any():
                    errors.append(f"Column '{col}' contains illegal infinite (inf) values.")

        return len(errors) == 0, errors
