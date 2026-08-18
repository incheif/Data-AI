import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
from core.visualization.validator import VisualizationValidator

def test_visualization_validator():
    # Setup dataframe
    df = pd.DataFrame({
        'category': ['Cat A', 'Cat B', 'Cat C'],
        'sales': [100.0, 150.0, 200.0],
        'date': pd.to_datetime(['2025-01-01', '2025-01-02', '2025-01-03']),
        'comments': ['Nice product', 'Very bad', 'Good choice']
    })

    # Expand the dataframe to have 50 rows for cardinality test
    df_large = pd.DataFrame({
        'unique_ids': [f"ID_{i}" for i in range(50)],
        'sales': [10.0] * 50
    })

    # 1. Test Valid Bar Spec
    success, errors = VisualizationValidator.validate_visual_spec(df, 'bar', 'category', 'sales')
    assert success
    assert len(errors) == 0

    # 2. Test Missing Axis Column
    success, errors = VisualizationValidator.validate_visual_spec(df, 'bar', 'fake_col', 'sales')
    assert not success
    assert any("does not exist" in err for err in errors)

    # 3. Test Non-numeric metric Y
    success, errors = VisualizationValidator.validate_visual_spec(df, 'bar', 'category', 'comments')
    assert not success
    assert any("must be numeric" in err for err in errors)

    # 4. Test Excessive cardinality guardrail
    success, errors = VisualizationValidator.validate_visual_spec(df_large, 'bar', 'unique_ids', 'sales', max_cardinality=30)
    assert not success
    assert any("excessive unique categories" in err.lower() for err in errors)

    # 5. Test Unsupported Chart Type
    success, errors = VisualizationValidator.validate_visual_spec(df, 'spider_chart', 'category', 'sales')
    assert not success
    assert any("unsupported chart type" in err.lower() for err in errors)

    print("VisualizationValidator unit tests completed successfully!")

if __name__ == "__main__":
    test_visualization_validator()
