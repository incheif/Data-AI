import plotly.express as px
import pandas as pd
from typing import List, Dict, Any, Optional
from core.dashboard.engine import Dashboard, DashboardComponent
from core.analytics.engine import AnalyticsEngine
from fpdf import FPDF

class ExecutivePDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(100, 116, 139)
        self.cell(0, 10, 'EXECUTIVE ANALYTICAL REPORT', border=0, ln=1, align='L')
        # Draw a line
        self.line(10, 20, 200, 20)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}  |  DataAI Workspace Report', border=0, ln=0, align='C')

    def chapter_title(self, num: int, label: str):
        self.set_font('Helvetica', 'B', 11)
        self.set_text_color(30, 41, 59)
        self.set_fill_color(241, 245, 249)
        self.cell(0, 8, f' {num}. {label}', border=0, ln=1, fill=True)
        self.ln(3)

    def print_kpi(self, title: str, value: str):
        self.set_font('Helvetica', '', 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 5, title.upper(), ln=1)
        self.set_font('Helvetica', 'B', 18)
        self.set_text_color(37, 99, 235)
        self.cell(0, 8, str(value), ln=1)
        self.set_text_color(0, 0, 0)
        self.ln(4)

    def print_table_data(self, df: pd.DataFrame):
        self.set_font('Helvetica', 'B', 8)
        self.set_fill_color(248, 250, 252)
        self.set_text_color(71, 85, 105)
        
        cols = df.columns.tolist()
        col_width = self.epw / max(1, len(cols))
        
        for col in cols:
            self.cell(col_width, 6, str(col), border=1, fill=True, align='C')
        self.ln()
        
        self.set_font('Helvetica', '', 8)
        self.set_text_color(15, 23, 42)
        
        for _, row in df.head(15).iterrows():
            for col in cols:
                val = str(row[col])
                # Truncate overly long values
                if len(val) > 30:
                    val = val[:27] + "..."
                self.cell(col_width, 6, val, border=1, align='C')
            self.ln()
        self.ln(4)

class ReportExporter:
    """
    Exports a structured Dashboard configuration and data into interactive HTML and formal PDF reports.
    """
    @staticmethod
    def generate_html_report(df: pd.DataFrame, dashboard: Dashboard) -> str:
        """
        Compiles the active dashboard configuration into a polished HTML report.
        """
        html_components = []
        
        for cid, comp in dashboard.components.items():
            title = comp.title
            spec = {
                "filters": comp.filters,
                "dimension": comp.dimensions[0] if comp.dimensions else None,
                "metric": comp.measures[0] if comp.measures else None,
            }
            
            if comp.type == "kpi":
                spec["operation"] = "aggregate_only"
                spec["aggregation"] = comp.aggregation or "sum"
                success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                
                if success and result_df is not None and not result_df.empty:
                    val = result_df["Value"].iloc[0]
                    val_str = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
                else:
                    val_str = "Error"
                    
                html_components.append(f"""
                <div class="col-md-4 mb-4">
                    <div class="card h-100 text-center shadow-sm">
                        <div class="card-body">
                            <h6 class="text-uppercase text-muted" style="font-size:0.75rem; font-weight:700; letter-spacing: 0.05em;">{title}</h6>
                            <h2 class="display-6 font-weight-bold text-primary">{val_str}</h2>
                            <small class="text-muted">Agg: {comp.aggregation or 'sum'}</small>
                        </div>
                    </div>
                </div>
                """)
                
            elif comp.type == "chart":
                spec["operation"] = "group_by" if comp.dimensions else "aggregate_only"
                spec["aggregation"] = comp.aggregation or "sum"
                success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                
                if success and result_df is not None:
                    chart_type = comp.visualization_config.get("chart_type", "bar")
                    x = comp.dimensions[0] if comp.dimensions else "Metric"
                    y = comp.measures[0] if comp.measures else "Value"
                    
                    try:
                        if chart_type == "bar":
                            fig = px.bar(result_df, x=x, y=y, title=title)
                        elif chart_type == "line":
                            fig = px.line(result_df, x=x, y=y, title=title)
                        elif chart_type == "scatter":
                            fig = px.scatter(result_df, x=x, y=y, title=title)
                        elif chart_type == "pie":
                            fig = px.pie(result_df, names=x, values=y, title=title)
                        else:
                            fig = px.bar(result_df, x=x, y=y, title=title)
                            
                        fig.update_layout(template="plotly_white")
                        fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
                    except Exception as e:
                        fig_html = f"<div class='alert alert-danger'>Error plotting chart: {e}</div>"
                else:
                    fig_html = f"<div class='alert alert-danger'>Error calculating chart data: {', '.join(errors)}</div>"
                    
                html_components.append(f"""
                <div class="col-md-6 mb-4">
                    <div class="card h-100 shadow-sm">
                        <div class="card-body">
                            <h5 class="card-title" style="font-size:1rem; font-weight:600;">{title}</h5>
                            <div class="chart-container">
                                {fig_html}
                            </div>
                        </div>
                    </div>
                </div>
                """)
                
            elif comp.type == "table":
                spec["operation"] = "group_by" if comp.dimensions else "filter_only"
                spec["aggregation"] = comp.aggregation or "sum" if comp.dimensions else None
                success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                
                if success and result_df is not None:
                    table_html = result_df.head(15).to_html(classes="table table-striped table-hover table-bordered", index=False)
                else:
                    table_html = f"<div class='alert alert-danger'>Error rendering table data: {', '.join(errors)}</div>"
                    
                html_components.append(f"""
                <div class="col-md-12 mb-4">
                    <div class="card shadow-sm">
                        <div class="card-body">
                            <h5 class="card-title" style="font-size:1rem; font-weight:600;">{title}</h5>
                            <div class="table-responsive">
                                {table_html}
                            </div>
                        </div>
                    </div>
                </div>
                """)
                
        grid_html = "\n".join(html_components)
        
        full_html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{dashboard.title}</title>
    <!-- Bootstrap CSS -->
    <link href="https://stackpath.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body {{
            background-color: #f8fafc;
            color: #1e293b;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            padding-bottom: 4rem;
        }}
        .report-header {{
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: white;
            padding: 3rem 1.5rem;
            margin-bottom: 2.5rem;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }}
        .card {{
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            overflow: hidden;
            background-color: #ffffff;
        }}
        .chart-container {{
            min-height: 380px;
        }}
        .table {{
            font-size: 0.9rem;
        }}
    </style>
</head>
<body>
    <div class="report-header text-center">
        <div class="container">
            <h1 class="display-4 font-weight-bold" style="font-size:2.5rem;">{dashboard.title}</h1>
            <p class="lead" style="color: #94a3b8; font-size:1.1rem;">{dashboard.description or "Automated Executive Analytics Summary"}</p>
        </div>
    </div>

    <div class="container">
        <div class="row">
            {grid_html}
        </div>
    </div>
</body>
</html>
"""
        return full_html

    @staticmethod
    def generate_pdf_report(df: pd.DataFrame, dashboard: Dashboard) -> bytes:
        """
        Compiles the active dashboard configuration and data into a print-ready PDF report.
        """
        pdf = ExecutivePDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        
        # Document title
        pdf.set_font('Helvetica', 'B', 18)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 10, dashboard.title, ln=1)
        
        # Description
        if dashboard.description:
            pdf.set_font('Helvetica', 'I', 10)
            pdf.set_text_color(71, 85, 105)
            pdf.cell(0, 8, dashboard.description, ln=1)
        pdf.ln(5)
        
        count = 1
        for cid, comp in dashboard.components.items():
            pdf.chapter_title(count, comp.title)
            count += 1
            
            spec = {
                "filters": comp.filters,
                "dimension": comp.dimensions[0] if comp.dimensions else None,
                "metric": comp.measures[0] if comp.measures else None,
            }
            
            if comp.type == "kpi":
                spec["operation"] = "aggregate_only"
                spec["aggregation"] = comp.aggregation or "sum"
                success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                
                if success and result_df is not None and not result_df.empty:
                    val = result_df["Value"].iloc[0]
                    val_str = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
                else:
                    val_str = "Error"
                pdf.print_kpi(comp.title, val_str)
                
            elif comp.type in ["chart", "table"]:
                spec["operation"] = "group_by" if comp.dimensions else "filter_only"
                spec["aggregation"] = comp.aggregation or "sum" if comp.dimensions else None
                success, result_df, errors = AnalyticsEngine.execute_spec(df, spec)
                
                if success and result_df is not None:
                    pdf.print_table_data(result_df)
                else:
                    pdf.set_font('Helvetica', 'I', 9)
                    pdf.set_text_color(239, 68, 68)
                    pdf.cell(0, 6, f"Error: {', '.join(errors)}", ln=1)
                    pdf.ln(3)
                    
        return pdf.output()
