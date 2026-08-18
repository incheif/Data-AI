import pandas as pd
import numpy as np
from datetime import datetime


class EDAAnalyzer:
    """
    Performs in-depth Exploratory Data Analysis on a DataFrame and
    compiles the findings into structured objects (for the UI) and a
    Markdown report (for download / AI narration).
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        self.categorical_cols = df.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()
        self.datetime_cols = df.select_dtypes(include=['datetime', 'datetimetz']).columns.tolist()

    # ------------------------------------------------------------------ #
    # High-level overview
    # ------------------------------------------------------------------ #
    def overview(self) -> dict:
        df = self.df
        total_cells = df.shape[0] * df.shape[1]
        missing = int(df.isnull().sum().sum())
        return {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "numeric_columns": len(self.numeric_cols),
            "categorical_columns": len(self.categorical_cols),
            "datetime_columns": len(self.datetime_cols),
            "duplicate_rows": int(df.duplicated().sum()),
            "total_missing": missing,
            "missing_pct": round((missing / total_cells * 100), 2) if total_cells else 0.0,
            "memory_mb": round(df.memory_usage(deep=True).sum() / (1024 ** 2), 3),
        }

    # ------------------------------------------------------------------ #
    # Missing-value analysis
    # ------------------------------------------------------------------ #
    def missing_analysis(self) -> pd.DataFrame:
        df = self.df
        miss = df.isnull().sum()
        out = pd.DataFrame({
            "Column": miss.index,
            "Missing": miss.values,
            "Missing %": (miss.values / len(df) * 100).round(2) if len(df) else 0,
            "Dtype": df.dtypes.astype(str).values,
        })
        return out[out["Missing"] > 0].sort_values("Missing", ascending=False).reset_index(drop=True)

    # ------------------------------------------------------------------ #
    # Numeric analysis (describe + shape stats + outliers)
    # ------------------------------------------------------------------ #
    def numeric_analysis(self) -> pd.DataFrame:
        if not self.numeric_cols:
            return pd.DataFrame()

        rows = []
        for col in self.numeric_cols:
            s = self.df[col].dropna()
            if s.empty:
                continue
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            outliers = int(((s < lower) | (s > upper)).sum())
            rows.append({
                "Column": col,
                "Count": int(s.count()),
                "Mean": round(s.mean(), 3),
                "Std": round(s.std(), 3),
                "Min": round(s.min(), 3),
                "25%": round(q1, 3),
                "Median": round(s.median(), 3),
                "75%": round(q3, 3),
                "Max": round(s.max(), 3),
                "Skew": round(s.skew(), 3) if s.count() > 2 else np.nan,
                "Kurtosis": round(s.kurtosis(), 3) if s.count() > 3 else np.nan,
                "Outliers (IQR)": outliers,
            })
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------ #
    # Categorical analysis (cardinality + top value)
    # ------------------------------------------------------------------ #
    def categorical_analysis(self) -> pd.DataFrame:
        if not self.categorical_cols:
            return pd.DataFrame()

        rows = []
        n = len(self.df)
        for col in self.categorical_cols:
            s = self.df[col].dropna()
            vc = s.value_counts()
            top_val = vc.index[0] if not vc.empty else None
            top_freq = int(vc.iloc[0]) if not vc.empty else 0
            unique = int(s.nunique())
            rows.append({
                "Column": col,
                "Unique": unique,
                "Cardinality %": round(unique / n * 100, 2) if n else 0,
                "Top Value": str(top_val),
                "Top Freq": top_freq,
                "Top %": round(top_freq / n * 100, 2) if n else 0,
            })
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------ #
    # Correlation matrix (numeric only)
    # ------------------------------------------------------------------ #
    def correlation(self) -> pd.DataFrame:
        if len(self.numeric_cols) < 2:
            return pd.DataFrame()
        return self.df[self.numeric_cols].corr().round(3)

    def top_correlations(self, threshold: float = 0.5) -> pd.DataFrame:
        """Returns the strongest absolute pairwise correlations."""
        corr = self.correlation()
        if corr.empty:
            return pd.DataFrame()
        pairs = []
        cols = corr.columns.tolist()
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr.iloc[i, j]
                if pd.notna(val) and abs(val) >= threshold:
                    pairs.append({"Feature A": cols[i], "Feature B": cols[j], "Correlation": val})
        out = pd.DataFrame(pairs)
        if not out.empty:
            out = out.reindex(out["Correlation"].abs().sort_values(ascending=False).index).reset_index(drop=True)
        return out

    # ------------------------------------------------------------------ #
    # Data-quality flags
    # ------------------------------------------------------------------ #
    def quality_flags(self) -> list:
        df = self.df
        flags = []

        # Constant columns
        constant = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]
        if constant:
            flags.append(f"**Constant columns** (single value, no signal): {', '.join(constant)}")

        # High-cardinality categoricals (likely IDs)
        n = len(df)
        high_card = [c for c in self.categorical_cols if n and df[c].nunique() / n > 0.9]
        if high_card:
            flags.append(f"**Likely identifier columns** (almost all unique): {', '.join(high_card)}")

        # Heavy missingness
        miss_pct = (df.isnull().mean() * 100)
        heavy = miss_pct[miss_pct > 40].index.tolist()
        if heavy:
            flags.append(f"**High missingness (>40%)**: {', '.join(heavy)} — consider dropping or imputing")

        # Duplicates
        dups = int(df.duplicated().sum())
        if dups:
            flags.append(f"**{dups} duplicate rows** detected — consider de-duplicating")

        # Highly skewed numerics
        skewed = []
        for c in self.numeric_cols:
            s = df[c].dropna()
            if s.count() > 2 and abs(s.skew()) > 2:
                skewed.append(c)
        if skewed:
            flags.append(f"**Highly skewed numeric columns** (|skew|>2): {', '.join(skewed)} — a transform may help")

        if not flags:
            flags.append("No major data-quality issues detected. ✅")
        return flags

    # ------------------------------------------------------------------ #
    # Markdown report
    # ------------------------------------------------------------------ #
    def build_markdown_report(self, dataset_name: str = "Dataset") -> str:
        ov = self.overview()
        lines = []
        lines.append(f"# Exploratory Data Analysis Report — {dataset_name}")
        lines.append(f"_Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}_\n")

        lines.append("## 1. Dataset Overview\n")
        lines.append(f"- **Rows:** {ov['rows']:,}")
        lines.append(f"- **Columns:** {ov['columns']} "
                     f"({ov['numeric_columns']} numeric, {ov['categorical_columns']} categorical, "
                     f"{ov['datetime_columns']} datetime)")
        lines.append(f"- **Missing values:** {ov['total_missing']:,} ({ov['missing_pct']}% of all cells)")
        lines.append(f"- **Duplicate rows:** {ov['duplicate_rows']:,}")
        lines.append(f"- **Memory footprint:** {ov['memory_mb']} MB\n")

        lines.append("## 2. Data Quality Flags\n")
        for f in self.quality_flags():
            lines.append(f"- {f}")
        lines.append("")

        miss = self.missing_analysis()
        lines.append("## 3. Missing Values\n")
        if miss.empty:
            lines.append("No missing values found. ✅\n")
        else:
            lines.append(miss.to_markdown(index=False))
            lines.append("")

        num = self.numeric_analysis()
        lines.append("## 4. Numeric Columns\n")
        if num.empty:
            lines.append("No numeric columns.\n")
        else:
            lines.append(num.to_markdown(index=False))
            lines.append("")

        cat = self.categorical_analysis()
        lines.append("## 5. Categorical Columns\n")
        if cat.empty:
            lines.append("No categorical columns.\n")
        else:
            lines.append(cat.to_markdown(index=False))
            lines.append("")

        top = self.top_correlations(threshold=0.5)
        lines.append("## 6. Notable Correlations (|r| >= 0.5)\n")
        if top.empty:
            lines.append("No strong correlations found.\n")
        else:
            lines.append(top.to_markdown(index=False))
            lines.append("")

        return "\n".join(lines)
