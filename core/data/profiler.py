import pandas as pd
import numpy as np

class DatasetProfiler:
    """
    Computes a comprehensive, reusable dataset profile once.
    This profile is cached in the application state and shared across
    components (UI, AI planner, Dashboard builder, ML engine).
    """
    @staticmethod
    def profile_dataframe(df: pd.DataFrame) -> dict:
        if df is None:
            return {}

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()
        datetime_cols = df.select_dtypes(include=['datetime', 'datetimetz']).columns.tolist()

        rows = int(df.shape[0])
        columns = int(df.shape[1])
        total_cells = rows * columns
        missing = int(df.isnull().sum().sum())
        missing_pct = round((missing / total_cells * 100), 2) if total_cells else 0.0
        duplicate_rows = int(df.duplicated().sum())
        memory_mb = round(df.memory_usage(deep=True).sum() / (1024 ** 2), 3)

        # Missing values per column
        miss_series = df.isnull().sum()
        missing_analysis = {}
        for col, count in miss_series.items():
            if count > 0:
                missing_analysis[col] = {
                    "count": int(count),
                    "pct": round(count / rows * 100, 2) if rows else 0.0,
                    "dtype": str(df.dtypes[col])
                }

        # Numeric column stats
        numeric_analysis = {}
        for col in numeric_cols:
            s = df[col].dropna()
            if s.empty:
                continue
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            outliers = int(((s < lower) | (s > upper)).sum())
            numeric_analysis[col] = {
                "count": int(s.count()),
                "mean": round(s.mean(), 3),
                "std": round(s.std(), 3),
                "min": round(s.min(), 3),
                "25%": round(q1, 3),
                "median": round(s.median(), 3),
                "75%": round(q3, 3),
                "max": round(s.max(), 3),
                "skew": round(s.skew(), 3) if s.count() > 2 else None,
                "kurtosis": round(s.kurtosis(), 3) if s.count() > 3 else None,
                "outliers_iqr": outliers
            }

        # Categorical column stats
        categorical_analysis = {}
        for col in categorical_cols:
            s = df[col].dropna()
            if s.empty:
                continue
            vc = s.value_counts()
            top_val = vc.index[0] if not vc.empty else None
            top_freq = int(vc.iloc[0]) if not vc.empty else 0
            unique = int(s.nunique())
            categorical_analysis[col] = {
                "unique": unique,
                "cardinality_pct": round(unique / rows * 100, 2) if rows else 0.0,
                "top_value": str(top_val),
                "top_freq": top_freq,
                "top_pct": round(top_freq / rows * 100, 2) if rows else 0.0
            }

        # Quality flags
        quality_flags = []
        constant_cols = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]
        if constant_cols:
            quality_flags.append(f"**Constant columns** (single value, no signal): {', '.join(constant_cols)}")

        high_card_cols = [c for c in categorical_cols if rows and df[c].nunique() / rows > 0.9]
        if high_card_cols:
            quality_flags.append(f"**Likely identifier columns** (almost all unique): {', '.join(high_card_cols)}")

        heavy_missing = [c for c, details in missing_analysis.items() if details["pct"] > 40]
        if heavy_missing:
            quality_flags.append(f"**High missingness (>40%)**: {', '.join(heavy_missing)}")

        if duplicate_rows:
            quality_flags.append(f"**{duplicate_rows} duplicate rows** detected")

        skewed_cols = []
        for c in numeric_cols:
            s = df[c].dropna()
            if s.count() > 2 and abs(s.skew()) > 2:
                skewed_cols.append(c)
        if skewed_cols:
            quality_flags.append(f"**Highly skewed numeric columns** (|skew|>2): {', '.join(skewed_cols)}")

        if not quality_flags:
            quality_flags.append("No major data-quality issues detected. ✅")

        # Correlation matrix
        correlation_matrix = {}
        if len(numeric_cols) >= 2:
            corr_df = df[numeric_cols].corr()
            correlation_matrix = corr_df.round(3).to_dict()

        # Identify roles and metadata
        time_dims = []
        for col in datetime_cols:
            time_dims.append(col)
        # Fallback detection for date string columns
        for col in categorical_cols:
            if any(date_word in col.lower() for date_word in ['date', 'time', 'year', 'month', 'day']):
                time_dims.append(col)

        measures = []
        for col in numeric_cols:
            # columns containing 'id' or 'zip' are likely identifier codes, not measures
            if not any(id_word in col.lower() for id_word in ['id', 'zip', 'code', 'phone', 'year']):
                measures.append(col)

        dimensions = [col for col in categorical_cols if col not in time_dims]

        # Build final profile
        profile = {
            "rows": rows,
            "columns": columns,
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
            "datetime_columns": datetime_cols,
            "total_missing": missing,
            "missing_pct": missing_pct,
            "duplicate_rows": duplicate_rows,
            "memory_mb": memory_mb,
            "columns_list": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "head": df.head().to_markdown(),
            "missing_analysis": missing_analysis,
            "numeric_analysis": numeric_analysis,
            "categorical_analysis": categorical_analysis,
            "quality_flags": quality_flags,
            "correlation_matrix": correlation_matrix,
            "time_dimensions": time_dims,
            "measures": measures,
            "dimensions": dimensions
        }
        return profile
