import streamlit as st
import pandas as pd
import plotly.express as px
from core.dashboard.engine import Dashboard, DashboardComponent, DashboardEditor
from core.analytics.engine import AnalyticsEngine
from core.analytics.validator import ResultValidator
from core.visualization.validator import VisualizationValidator
from infrastructure.sharing.sharing import SharingRepository
from infrastructure.reporting.exporter import ReportExporter

BRAND_SEQUENCE = ["#3b82f6", "#60a5fa", "#22d3ee", "#a78bfa", "#f472b6", "#34d399"]
CHART_FONT = dict(family="Inter, sans-serif", color="#cbd5e1", size=13)

def style_plotly_figure(fig):
    """Applies premium styling to dashboard Plotly figures."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.35)",
        font=CHART_FONT,
        title_font=dict(family="Inter, sans-serif", size=15, color="#f1f5f9"),
        colorway=BRAND_SEQUENCE,
        margin=dict(l=10, r=10, t=40, b=10),
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,0.1)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.1)")
    return fig

def render_dashboard_tab(df: pd.DataFrame, session, api_key: str, model_name: str):
    """Renders the executive dashboard and refinement options."""
    if not api_key:
        st.warning("⚠️ Please provide a Gemini API Key in the sidebar to configure the AI Dashboard builder.")
        return

    # Instantiate LLM interface
    from infrastructure.llm.gemini import LLMInterface
    llm = LLMInterface(api_key=api_key, model_name=model_name)
    editor = DashboardEditor(llm)

    # 1. Welcome Screen / Initial Generation
    if session.dashboard is None:
        st.markdown("### 📊 Executive Dashboard Creator")
        st.markdown(
            "Configure a formal, analytical workspace layout matching your business goals. "
            "Describe the indicators and trends you want to highlight below."
        )
        
        user_prompt = st.text_area(
            "Dashboard Requirements Prompt", 
            placeholder="e.g., Build a sales overview containing total profit KPI, regional sales bar chart, and product revenue trends."
        )
        
        if st.button("Generate Dashboard Report", type="primary"):
            with st.spinner("AI Architect is designing your analytical layout..."):
                session.dashboard = editor.generate_initial_dashboard(user_prompt, session.profile)
                st.success("Executive dashboard generated successfully!")
                st.rerun()
        return

    # 2. Render Existing Dashboard
    dashboard = session.dashboard
    st.markdown(f"## 📈 {dashboard.title}")
    if dashboard.description:
        st.markdown(f"*{dashboard.description}*")
    st.markdown("---")

    # Group components
    kpis = []
    charts = []
    tables = []
    for cid, comp in dashboard.components.items():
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

        st.markdown("<br>", unsafe_allow_html=True)

    # Render Charts (2 columns grid)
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
                            # Visual validation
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
                                st.warning(f"⚠️ Guardrail blocked chart '{comp.title}': {', '.join(vis_errors)}")
                        else:
                            st.error(f"Result validation failed for '{comp.title}': {', '.join(val_errors)}")
                    else:
                        st.error(f"Calculation failed for '{comp.title}': {', '.join(errors)}")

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

    # 3. Share & Export controls
    st.markdown("### 🔗 Share & Export Report")
    col_dl, col_sh = st.columns(2)
    
    with col_dl:
        # Exporter Compile
        html_content = ReportExporter.generate_html_report(df, dashboard)
        st.download_button(
            label="📥 Download Interactive Report (HTML)",
            data=html_content,
            file_name="executive_dashboard.html",
            mime="text/html",
            use_container_width=True
        )
        pdf_content = ReportExporter.generate_pdf_report(df, dashboard)
        st.download_button(
            label="📥 Download Executive Summary (PDF)",
            data=pdf_content,
            file_name="executive_dashboard.pdf",
            mime="application/pdf",
            use_container_width=True
        )
        
    with col_sh:
        with st.popover("🔗 Get Shareable Link", use_container_width=True):
            st.markdown("##### Share Link")
            if st.button("Generate Link", type="primary", use_container_width=True):
                repo = SharingRepository()
                dash_id = repo.save_dashboard(dashboard.to_dict(), df, passcode=None, dataset_name="Shared Data")
                
                share_url = f"http://localhost:8501/?dash_id={dash_id}"
                st.success("Link generated successfully!")
                st.code(share_url, language="text")

    # Reset option
    if st.button("Reset Dashboard Layout"):
        session.dashboard = None
        st.rerun()

    # 4. Refinement Chat Input
    query = st.chat_input("Refine layout (e.g. 'remove Monthly Profit card', 'change regional chart to line chart')...")
    if query:
        with st.spinner("Applying edits to dashboard config..."):
            updated_dash, explanation = editor.edit_dashboard(query, dashboard, session.profile)
            session.dashboard = updated_dash
            st.toast(f"Edit applied: {explanation}")
            st.rerun()
