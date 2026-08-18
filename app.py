import streamlit as st
import pandas as pd
from core.data.processor import DataProcessor
from infrastructure.llm.gemini import LLMInterface
from core.visualization.renderer import Visualizer
from core.ml.engine import MLEngine
from core.analytics.eda import EDAAnalyzer
from app_state.session import AppSession
from core.data.profiler import DatasetProfiler
import plotly.express as px
import pickle
import io

# Feature flag: ML section is hidden until it is complete
SHOW_ML = False

# ---- Shared visual system (keeps every chart on-brand & legible on dark UI) ----
BRAND_SEQUENCE = ["#3b82f6", "#60a5fa", "#22d3ee", "#a78bfa", "#f472b6", "#34d399"]
CHART_FONT = dict(family="Inter, sans-serif", color="#cbd5e1", size=13)


def style_chart(fig, height=None, show_legend=True):
    """Applies a consistent, professional dark theme to any Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.35)",
        font=CHART_FONT,
        title_font=dict(family="Inter, sans-serif", size=16, color="#f1f5f9"),
        colorway=BRAND_SEQUENCE,
        margin=dict(l=12, r=12, t=50, b=12),
        showlegend=show_legend,
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,0.15)", zerolinecolor="rgba(148,163,184,0.25)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.15)", zerolinecolor="rgba(148,163,184,0.25)")
    if height:
        fig.update_layout(height=height)
    return fig


def section_header(title, subtitle=None):
    """Renders a clean, consistent section header for report sections."""
    st.markdown(
        f"<div style='margin:0.5rem 0 0.25rem 0;'>"
        f"<span style='font-size:1.05rem;font-weight:600;color:#f1f5f9;'>{title}</span></div>",
        unsafe_allow_html=True,
    )
    if subtitle:
        st.markdown(
            f"<div style='color:#94a3b8;font-size:0.85rem;margin-bottom:0.75rem;'>{subtitle}</div>",
            unsafe_allow_html=True,
        )

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page Config
st.set_page_config(
    page_title="DataAI - Intelligent Analytics",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Look
st.markdown("""
<style>
    /* Global Styles */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Gradient Background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: white;
    }

    /* Glassmorphism Cards */
    div.block-container {
        padding-top: 2rem;
    }

    .stCard {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 20px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 20px;
    }
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #0f172a;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Custom Buttons */
    .stButton>button {
        background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4);
    }

    /* Headers */
    h1, h2, h3 {
        background: linear-gradient(90deg, #fff, #94a3b8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)

# Application State
session = AppSession()
session.initialize()

# ------------------ Share Link Resolver ------------------
from infrastructure.sharing.sharing import SharingRepository
repo = SharingRepository()

dash_id = st.query_params.get("dash_id")
if dash_id:
    # Render dashboard standalone guest portal
    st.markdown("""
        <style>
            section[data-testid="stSidebar"] {
                display: none !important;
            }
            .stAppHeader {
                display: none !important;
            }
        </style>
    """, unsafe_allow_html=True)
    
    retrieved = repo.get_dashboard(dash_id)
    if not retrieved:
        st.error("🚫 Shared dashboard not found or has been removed.")
        st.stop()
        
    config, requires_password, df = retrieved
    
    # Render Dashboard standalone view
    from core.dashboard.engine import Dashboard
    from app_state.dashboard_view import render_dashboard_tab, style_plotly_figure
    from core.visualization.validator import VisualizationValidator
    from core.analytics.engine import AnalyticsEngine
    from core.analytics.validator import ResultValidator
    from infrastructure.reporting.exporter import ReportExporter
    
    st.markdown(f"## 📊 Shared Executive Report: {config.get('title')}")
    if config.get('description'):
        st.markdown(f"*{config.get('description')}*")
    st.markdown("---")
    
    # Render components
    kpis = []
    charts = []
    tables = []
    for cid, comp_data in config.get("components", {}).items():
        from core.dashboard.engine import DashboardComponent
        comp = DashboardComponent.from_dict(comp_data)
        if comp.type == "kpi":
            kpis.append(comp)
        elif comp.type == "chart":
            charts.append(comp)
        elif comp.type == "table":
            tables.append(comp)

    # Render KPIs Row
    if kpis:
        kpi_cols = st.columns(len(kpis))
        for idx, comp in enumerate(kpis):
            with kpi_cols[idx]:
                spec = {
                    "operation": "aggregate_only",
                    "metric": comp.measures[0] if comp.measures else None,
                    "aggregation": comp.aggregation or "sum",
                    "filters": comp.filters
                }
                success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                
                if success and result_df is not None:
                    val_success, val_errors = ResultValidator.validate_result(result_df)
                    if val_success:
                        val = result_df["Value"].iloc[0]
                        val_str = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
                        st.metric(label=comp.title, value=val_str)
                    else:
                        st.error(f"KPI validation error: {', '.join(val_errors)}")
                else:
                    st.error(f"Calculation failed: {', '.join(errors)}")

    # Render Charts
    if charts:
        for i in range(0, len(charts), 2):
            cols = st.columns(2)
            for idx, comp in enumerate(charts[i:i+2]):
                with cols[idx]:
                    spec = {
                        "operation": "group_by" if comp.dimensions else "aggregate_only",
                        "dimension": comp.dimensions[0] if comp.dimensions else None,
                        "metric": comp.measures[0] if comp.measures else None,
                        "aggregation": comp.aggregation or "sum",
                        "filters": comp.filters
                    }
                    success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                    if success and result_df is not None:
                        val_success, val_errors = ResultValidator.validate_result(result_df)
                        if val_success:
                            chart_type = comp.visualization_config.get("chart_type", "bar")
                            x_col = comp.dimensions[0] if comp.dimensions else "Metric"
                            y_col = comp.measures[0] if comp.measures else "Value"
                            
                            vis_success, vis_errors = VisualizationValidator.validate_visual_spec(
                                result_df, chart_type, x_col, y_col
                            )
                            if vis_success:
                                try:
                                    if chart_type == "bar":
                                        fig = px.bar(result_df, x=x_col, y=y_col, title=comp.title)
                                    elif chart_type == "line":
                                        fig = px.line(result_df, x=x_col, y=y_col, title=comp.title)
                                    elif chart_type == "scatter":
                                        fig = px.scatter(result_df, x=x_col, y=y_col, title=comp.title)
                                    elif chart_type == "pie":
                                        fig = px.pie(result_df, names=x_col, values=y_col, title=comp.title)
                                    else:
                                        fig = px.bar(result_df, x=x_col, y=y_col, title=comp.title)
                                    
                                    st.plotly_chart(style_plotly_figure(fig), use_container_width=True)
                                except Exception as e:
                                    st.error(f"Render exception: {e}")
                            else:
                                st.warning(f"⚠️ Blocked: {', '.join(vis_errors)}")
                        else:
                            st.error(f"Validation failed: {', '.join(val_errors)}")
                    else:
                        st.error(f"Calculation failed: {', '.join(errors)}")

    # Render Tables
    if tables:
        for comp in tables:
            st.markdown(f"#### 📋 {comp.title}")
            spec = {
                "operation": "group_by" if comp.dimensions else "filter_only",
                "dimension": comp.dimensions[0] if comp.dimensions else None,
                "metric": comp.measures[0] if comp.measures else None,
                "aggregation": comp.aggregation or "sum" if comp.dimensions else None,
                "filters": comp.filters
            }
            success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
            if success and result_df is not None:
                val_success, val_errors = ResultValidator.validate_result(result_df)
                if val_success:
                    st.dataframe(result_df.head(15), use_container_width=True)
                else:
                    st.error(f"Table validation error: {', '.join(val_errors)}")
            else:
                st.error(f"Table calculation failed: {', '.join(errors)}")
                
    st.markdown("---")
    html_content = ReportExporter.generate_html_report(df, Dashboard.from_dict(config))
    st.download_button(
        label="📥 Download Interactive Report (HTML)",
        data=html_content,
        file_name="shared_executive_dashboard.html",
        mime="text/html",
        use_container_width=True
    )
    pdf_content = ReportExporter.generate_pdf_report(df, Dashboard.from_dict(config))
    st.download_button(
        label="📥 Download Executive Summary (PDF)",
        data=pdf_content,
        file_name="shared_executive_dashboard.pdf",
        mime="application/pdf",
        use_container_width=True
    )
    st.stop()

# Sidebar
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4712/4712035.png", width=60)
    st.title("DataAI Agent")
    st.markdown("---")
    
    # Get API key from env or user input
    env_api_key = os.getenv("GEMINI_API_KEY") or ""
    api_key = st.text_input("Gemini API Key", value=env_api_key, type="password", placeholder="Enter your Google AI Key")
    
    # Model Selection
    model_name = st.selectbox(
        "Select Model", 
        ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-pro"],
        index=0,
        help="Switch models if you encounter quota limits."
    )
    
    st.markdown("### Upload Data")

    uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=['csv', 'xlsx', 'xls'])
    
    if uploaded_file is not None:
        processor = DataProcessor()
        try:
            df = processor.load_data(uploaded_file)
            session.data = df
            session.summary = processor.get_summary(df)
            session.profile = DatasetProfiler.profile_dataframe(df)
            st.success("Data Loaded Successfully!")
        except Exception as e:
            st.error(f"Error: {e}")

    st.markdown("---")
    st.info("💡 **Tip**: Use the AI tabs to generate insights without writing code.")

# Main Application
st.title("📊 Intelligent Data Analysis")
st.markdown("Welcome to your personal AI data scientist. Upload your data and let's explore.")

if session.data is not None:
    df = session.data
    if session.profile is None:
        session.profile = DatasetProfiler.profile_dataframe(df)
    summary = session.summary
    profile = session.profile
    
    tab_labels = ["🔍 Data Overview", "🔬 Deep EDA", "📈 Visual Studio", "🤖 AI Insights"]
    if SHOW_ML:
        tab_labels.append("🧠 ML Forge")
    tab_labels.append("📊 Dashboard")
    tabs = st.tabs(tab_labels)
    
    # --- Tab 1: Data Overview ---
    with tabs[0]:
        col1, col2, col3 = st.columns(3)
        col1.metric("Rows", summary['rows'])
        col2.metric("Columns", summary['columns'])
        col3.metric("Missing Values", summary['missing_values'])
        
        st.markdown("### Dataset Preview")
        st.dataframe(df.head(10), use_container_width=True)
        
        st.markdown("### Column Statistics")
        st.dataframe(df.describe(), use_container_width=True)

    # --- Tab 2: Deep EDA ---
    with tabs[1]:
        analyzer = EDAAnalyzer(df)
        ov = analyzer.overview()

        st.markdown(
            "<h3 style='margin-bottom:0.1rem;'>Exploratory Data Analysis</h3>"
            f"<div style='color:#94a3b8;font-size:0.9rem;margin-bottom:1.2rem;'>"
            f"Automated statistical profile of "
            f"<b style='color:#cbd5e1'>{getattr(uploaded_file, 'name', 'your dataset')}</b> "
            f"&middot; {ov['rows']:,} records &times; {ov['columns']} fields</div>",
            unsafe_allow_html=True,
        )

        # ---- Dataset summary scorecards ----
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Records", f"{ov['rows']:,}")
        m2.metric("Fields", ov['columns'])
        m3.metric("Missing Cells", f"{ov['missing_pct']}%", f"{ov['total_missing']:,} cells", delta_color="off")
        m4.metric("Duplicate Rows", f"{ov['duplicate_rows']:,}")

        m5, m6, m7, m8 = st.columns(4)
        m5.metric("Numeric", ov['numeric_columns'])
        m6.metric("Categorical", ov['categorical_columns'])
        m7.metric("Datetime", ov['datetime_columns'])
        m8.metric("In Memory", f"{ov['memory_mb']} MB")

        st.divider()

        # ---- Data quality assessment ----
        section_header("Data Quality Assessment",
                       "Automated diagnostics flagging issues that affect downstream analysis.")
        flags = analyzer.quality_flags()
        if len(flags) == 1 and flags[0].startswith("No major"):
            st.success("No major data-quality issues detected.")
        else:
            for flag in flags:
                st.markdown(
                    f"<div style='background:rgba(59,130,246,0.08);border-left:3px solid #3b82f6;"
                    f"padding:0.55rem 0.9rem;border-radius:4px;margin-bottom:0.4rem;font-size:0.9rem;'>"
                    f"{flag}</div>",
                    unsafe_allow_html=True,
                )

        st.divider()

        # ---- Missing values ----
        section_header("Missing Values", "Completeness of each field across all records.")
        miss = analyzer.missing_analysis()
        if miss.empty:
            st.success("Every field is fully populated — no missing values.")
        else:
            mc1, mc2 = st.columns([1, 1])
            with mc1:
                st.dataframe(miss, use_container_width=True, hide_index=True)
            with mc2:
                fig_miss = px.bar(miss, x="Missing %", y="Column", orientation="h",
                                  color="Missing %", color_continuous_scale="Blues")
                fig_miss.update_layout(coloraxis_showscale=False, yaxis_title=None)
                st.plotly_chart(style_chart(fig_miss, height=max(220, 40 * len(miss))),
                                use_container_width=True)

        st.divider()

        # ---- Numeric fields ----
        section_header("Numeric Fields",
                       "Central tendency, dispersion, distribution shape and outlier counts (IQR method).")
        num = analyzer.numeric_analysis()
        if num.empty:
            st.info("No numeric fields in this dataset.")
        else:
            st.dataframe(num, use_container_width=True, hide_index=True)
            dist_col = st.selectbox("Inspect distribution", num["Column"].tolist(), key="eda_dist")
            fig_dist = px.histogram(df, x=dist_col, marginal="box", nbins=40,
                                    color_discrete_sequence=[BRAND_SEQUENCE[0]])
            fig_dist.update_layout(title=f"Distribution — {dist_col}", bargap=0.05)
            st.plotly_chart(style_chart(fig_dist, show_legend=False), use_container_width=True)

        st.divider()

        # ---- Categorical fields ----
        section_header("Categorical Fields",
                       "Cardinality and dominant categories for each non-numeric field.")
        cat = analyzer.categorical_analysis()
        if cat.empty:
            st.info("No categorical fields in this dataset.")
        else:
            st.dataframe(cat, use_container_width=True, hide_index=True)
            cat_col = st.selectbox("Inspect value distribution", cat["Column"].tolist(), key="eda_cat")
            vc = df[cat_col].value_counts().head(15).reset_index()
            vc.columns = [cat_col, "Count"]
            fig_cat = px.bar(vc, x="Count", y=cat_col, orientation="h",
                             color="Count", color_continuous_scale="Blues")
            fig_cat.update_layout(title=f"Top Categories — {cat_col}",
                                  coloraxis_showscale=False, yaxis_title=None,
                                  yaxis=dict(categoryorder="total ascending"))
            st.plotly_chart(style_chart(fig_cat, height=max(220, 32 * len(vc))), use_container_width=True)

        st.divider()

        # ---- Correlations ----
        section_header("Correlation Structure",
                       "Linear relationships between numeric fields (Pearson).")
        corr = analyzer.correlation()
        if corr.empty:
            st.info("At least two numeric fields are required to assess correlations.")
        else:
            cc1, cc2 = st.columns([3, 2])
            with cc1:
                fig_corr = px.imshow(corr, text_auto=".2f", aspect="auto",
                                     color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
                fig_corr.update_layout(title="Correlation Matrix")
                st.plotly_chart(style_chart(fig_corr, show_legend=False), use_container_width=True)
            with cc2:
                top_corr = analyzer.top_correlations(threshold=0.5)
                st.markdown(
                    "<div style='color:#cbd5e1;font-size:0.9rem;font-weight:600;margin-top:0.5rem;'>"
                    "Strongest relationships (|r| ≥ 0.5)</div>", unsafe_allow_html=True)
                if top_corr.empty:
                    st.caption("No strong linear correlations found.")
                else:
                    st.dataframe(top_corr, use_container_width=True, hide_index=True)

        st.divider()

        # ---- Report & AI narrative ----
        section_header("Analysis Report",
                       "Export the full profile, or generate an executive summary of the findings.")
        report_md = analyzer.build_markdown_report(dataset_name=getattr(uploaded_file, "name", "Dataset"))

        rc1, rc2 = st.columns([1, 1])
        with rc1:
            gen_narrative = st.button("Generate Executive Summary", use_container_width=True, type="primary")
        with rc2:
            st.download_button(
                "Download Report (Markdown)",
                data=report_md.encode("utf-8"),
                file_name="eda_report.md",
                mime="text/markdown",
                use_container_width=True,
            )

        if gen_narrative:
            if not api_key:
                st.warning("Enter your Gemini API Key in the sidebar to generate the executive summary.")
            else:
                with st.spinner("Analyzing findings and drafting the summary..."):
                    narrative = LLMInterface(api_key, model_name=model_name).narrate_eda_report(report_md)
                    session.eda_narrative = narrative

        if session.eda_narrative:
            st.markdown(
                "<div style='background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.08);"
                "border-radius:10px;padding:1.2rem 1.5rem;margin-top:0.8rem;'>"
                "<div style='color:#94a3b8;font-size:0.8rem;text-transform:uppercase;letter-spacing:0.05em;"
                "margin-bottom:0.6rem;'>Executive Summary</div>",
                unsafe_allow_html=True,
            )
            st.markdown(session.eda_narrative)
            st.markdown("</div>", unsafe_allow_html=True)

            full_report = report_md + "\n\n## 7. Executive Summary\n\n" + session.eda_narrative
            st.download_button(
                "Download Full Report + Summary (Markdown)",
                data=full_report.encode("utf-8"),
                file_name="eda_report_full.md",
                mime="text/markdown",
                use_container_width=True,
            )

        with st.expander("Preview report source (Markdown)"):
            st.code(report_md, language="markdown")

    # --- Tab 3: Visual Studio ---
    with tabs[2]:
        st.markdown("### Create Visualization")
        
        viz_col1, viz_col2 = st.columns([1, 3])
        
        with viz_col1:
            plot_type = st.selectbox("Chart Type", ["scatter", "line", "bar", "histogram", "box", "heatmap"])
            
            columns = df.columns.tolist()
            x_col = st.selectbox("X-Axis", columns)
            y_col = st.selectbox("Y-Axis", columns, index=1 if len(columns) > 1 else 0)
            color_col = st.selectbox("Color Grouping (Optional)", [None] + columns)
            
        with viz_col2:
            if st.button("Generate Plot", key="gen_plot"):
                viz = Visualizer()
                fig = viz.create_plot(df, plot_type, x_col, y_col, color_col)
                if isinstance(fig, str):
                    st.error(fig)
                else:
                    st.plotly_chart(fig, use_container_width=True)

    # --- Tab 4: AI Insights ---
    with tabs[3]:
        st.markdown("### Talk to your Data")
        
        llm = LLMInterface(api_key, model_name=model_name)
        
        if not api_key:
            st.warning("Please enter your Gemini API Key in the sidebar to use AI features.")
        else:
            # Suggestions
            if st.button("Generate Automated Suggestions"):
                with st.spinner("AI is analyzing your data..."):
                    suggestions = llm.suggest_plots(profile)
                    if suggestions:
                        for s in suggestions:
                            with st.expander(f"💡 {s.get('title', 'Suggestion')}"):
                                st.write(f"**Reason:** {s.get('reason')}")
                                st.code(f"Suggested columns: {s.get('columns')}")
                    else:
                        st.info("No specific suggestions generated.")

            st.divider()
            
            user_query = st.text_area("Ask a question about your data:", placeholder="e.g., Which category has the highest average sales? Show me a graph.")
            if st.button("Get Answer"):
                if user_query:
                    with st.spinner("Agent is analyzing and querying data..."):
                        result = llm.query_with_agent(df, user_query)
                        
                        # Handle both old string format and new dict format for backward compatibility
                        if isinstance(result, dict):
                            st.markdown("### 🤖 Agent Response")
                            st.markdown(result.get('answer', 'No response'))
                            
                            # Display graphs if any
                            if result.get('figures') and result.get('graph_specs'):
                                st.divider()
                                st.markdown("### 📊 Generated Visualizations")
                                
                                figures = result['figures']
                                graph_specs = result['graph_specs']
                                
                                # Display each graph
                                for i, (fig, spec) in enumerate(zip(figures, graph_specs)):
                                    with st.expander(f"📈 {spec.get('title', f'Graph {i+1}')}", expanded=True):
                                        st.markdown(f"**Description:** {spec.get('description', 'N/A')}")
                                        
                                        # Show graph details
                                        col1, col2, col3 = st.columns(3)
                                        col1.metric("Plot Type", spec.get('plot_type', 'N/A').title())
                                        col2.metric("X-Axis", spec.get('x_axis', 'N/A'))
                                        col3.metric("Y-Axis", spec.get('y_axis', 'N/A') if spec.get('y_axis') else 'N/A')
                                        
                                        # Display the actual graph
                                        st.plotly_chart(fig, use_container_width=True)
                        else:
                            # Backward compatibility for old string format
                            st.markdown("### 🤖 Agent Response")
                            st.markdown(result)


    # --- Tab 5: ML Forge (hidden behind SHOW_ML flag until complete) ---
    if SHOW_ML:
        # --- Tab 4: ML Forge ---
        with tabs[4]:
            st.markdown("### 🛠️ Train & Evaluate Models")
        
            ml_col1, ml_col2 = st.columns([1, 1])
        
            with ml_col1:
                task_type = st.selectbox("Task Type", ["regression", "classification"])
                target_col = st.selectbox("Target Variable", df.columns.tolist())
                feature_cols = st.multiselect("Features", [c for c in df.columns if c != target_col])
            
            with ml_col2:
                model_type = st.selectbox("Algorithm", ["random_forest", "linear/logistic"])
                if st.button("Train Model", use_container_width=True):
                    if not feature_cols:
                        st.error("Please select features.")
                    else:
                        with st.spinner("Training model..."):
                            engine = MLEngine()
                            results = engine.train_model(df, target_col, feature_cols, task_type, model_type)
                        
                            if 'error' not in results:
                                session.trained_model = results['model']
                                session.ml_results = results
                                session.task_type = task_type
                                st.success("Model Trained Successfully!")
                            else:
                                st.error(f"Training Failed: {results['error']}")
    
            if session.ml_results:
                results = session.ml_results
            
                st.divider()
            
                eval_col1, eval_col2 = st.columns([1, 2])
            
                with eval_col1:
                    st.markdown("#### 📊 Metrics")
                    st.json(results['metrics'])
                
                    # Download model
                    model_pkl = pickle.dumps(results['model'])
                    st.download_button(
                        label="📥 Download Model (.pkl)",
                        data=model_pkl,
                        file_name=f"model_{task_type}.pkl",
                        mime="application/octet-stream",
                        use_container_width=True
                    )
                
                with eval_col2:
                    st.markdown("#### 📈 Performance Graph")
                    viz = Visualizer()
                    if session.task_type == 'regression':
                        fig = viz.plot_regression_results(results['y_test'], results['preds'])
                    else:
                        fig = viz.plot_classification_results(results['y_test'], results['preds'])
                    st.plotly_chart(fig, use_container_width=True)
    
                st.divider()
                st.markdown("#### 🧪 Test & Predict")
            
                test_mode = st.radio("Choose Testing Mode", ["Manual Entry", "Batch Upload (CSV/Excel)"], horizontal=True)
            
                if test_mode == "Manual Entry":
                    with st.expander("📝 Manual Prediction", expanded=True):
                        test_input = {}
                        # Use a grid for inputs
                        num_feats = len(feature_cols)
                        grid_size = 3
                        for i in range(0, num_feats, grid_size):
                            cols = st.columns(grid_size)
                            for j in range(grid_size):
                                if i + j < num_feats:
                                    feat = feature_cols[i + j]
                                    with cols[j]:
                                        # Suggest default value based on data type
                                        default_val = "0"
                                        if df[feat].dtype in ['float64', 'int64']:
                                            default_val = str(df[feat].mean().round(2))
                                        test_input[feat] = st.text_input(f"{feat}", value=default_val)

                        if st.button("🚀 Run Manual Prediction", use_container_width=True):
                            try:
                                input_df = pd.DataFrame([test_input])
                                for col in input_df.columns:
                                    input_df[col] = pd.to_numeric(input_df[col], errors='ignore')
                            
                                # Note: We use original features used for training
                                training_features = results['feature_cols'] # These might be dummified
                                raw_features = feature_cols # Original features selected by user
                            
                                X_dummy = pd.get_dummies(pd.concat([df[raw_features], input_df]), drop_first=True).iloc[-1:]
                                X_dummy = X_dummy.reindex(columns=training_features, fill_value=0)
                            
                                prediction = results['model'].predict(X_dummy)
                            
                                st.balloons()
                                st.success(f"### Predicted {target_col}: **{prediction[0]}**")
                            except Exception as e:
                                st.error(f"Prediction Error: {e}")

                else:
                    with st.expander("📂 Batch Prediction", expanded=True):
                        test_file = st.file_uploader("Upload Test Data (Must have similar columns)", type=['csv', 'xlsx'])
                        if test_file:
                            try:
                                test_df = DataProcessor().load_data(test_file)
                                st.write("Preview of Uploaded Data:")
                                st.dataframe(test_df.head(), use_container_width=True)
                            
                                if st.button("⚡ Run Batch Prediction"):
                                    # Note: We use original features used for training
                                    training_features = results['feature_cols'] # These might be dummified
                                    raw_features = feature_cols # Original features selected by user

                                    # Align columns with training data
                                    X_test_batch = pd.get_dummies(test_df[raw_features], drop_first=True)
                                    X_test_batch = X_test_batch.reindex(columns=training_features, fill_value=0)
                                
                                    predictions = results['model'].predict(X_test_batch)
                                    test_df[f'Predicted_{target_col}'] = predictions
                                
                                    st.success("Batch Prediction Complete!")
                                    st.dataframe(test_df[[*raw_features, f'Predicted_{target_col}']], use_container_width=True)
                                
                                    # Download results
                                    csv = test_df.to_csv(index=False).encode('utf-8')
                                    st.download_button(
                                        "📥 Download Prediction Results",
                                        csv,
                                        "predictions.csv",
                                        "text/csv",
                                        use_container_width=True
                                    )
                            except Exception as e:
                                st.error(f"Batch Error: {e}")

    # --- Tab: Dashboard ---
    with tabs[len(tab_labels) - 1]:
        from app_state.dashboard_view import render_dashboard_tab
        render_dashboard_tab(df, session, api_key, model_name)

else:
    # Empty State Hero
    st.markdown("""
    <div style="text-align: center; padding: 50px;">
        <h2>🚀 Ready to Analyze?</h2>
        <p style="color: #94a3b8;">Upload your CSV or Excel file on the sidebar to get started.</p>
    </div>
    """, unsafe_allow_html=True)
