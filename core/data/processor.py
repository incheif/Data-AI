import pandas as pd
import io

class DataProcessor:
    def load_data(self, uploaded_file):
        """Loads data from CSV or Excel file."""
        if uploaded_file is None:
            return None
        
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            elif uploaded_file.name.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(uploaded_file)
            else:
                return None
            return df
        except Exception as e:
            raise Exception(f"Error loading file: {e}")

    def get_summary(self, df):
        """Returns a basic summary of the dataframe."""
        if df is None:
            return None
        
        summary = {
            "rows": df.shape[0],
            "columns": df.shape[1],
            "missing_values": df.isnull().sum().sum(),
            "columns_list": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "head": df.head().to_markdown()
        }
        print(summary)
        return summary

    def get_column_stats(self, df):
        """Returns descriptive statistics."""
        return df.describe().to_markdown()
