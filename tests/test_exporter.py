import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
from core.dashboard.engine import Dashboard, DashboardComponent
from infrastructure.reporting.exporter import ReportExporter

def test_report_exporter():
    df = pd.DataFrame({
        'city': ['Dallas', 'Austin', 'Houston'],
        'sales': [5000, 7000, 3000]
    })
    
    dash = Dashboard(title="Texas Sales Summary", description="Weekly analytical review")
    
    # KPI component
    dash.components["comp_1"] = DashboardComponent(
        id="comp_1",
        type="kpi",
        title="Sum Sales",
        dimensions=[],
        measures=["sales"],
        aggregation="sum"
    )
    
    # Chart component
    dash.components["comp_2"] = DashboardComponent(
        id="comp_2",
        type="chart",
        title="Sales by City Chart",
        dimensions=["city"],
        measures=["sales"],
        aggregation="sum",
        visualization_config={"chart_type": "bar"}
    )
    
    html = ReportExporter.generate_html_report(df, dash)
    
    assert isinstance(html, str)
    assert "<html" in html.lower()
    assert "Texas Sales Summary" in html
    assert "Sales by City Chart" in html
    assert "plotly" in html.lower()
    
    # 2. Test PDF Report Exporter
    pdf_bytes = ReportExporter.generate_pdf_report(df, dash)
    assert isinstance(pdf_bytes, bytearray) or isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 0
    # PDF header signature check
    assert pdf_bytes.startswith(b'%PDF')
    
    print("ReportExporter unit tests completed successfully!")

if __name__ == "__main__":
    test_report_exporter()
