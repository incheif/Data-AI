import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
import numpy as np
from core.analytics.engine import AnalyticsEngine
from core.analytics.validator import ResultValidator

def test_analytics_engine_and_validator():
    # Sample DataFrame
    df = pd.DataFrame({
        'region': ['North', 'South', 'North', 'South', 'East'],
        'sales': [100.0, 150.0, 200.0, 50.0, 300.0],
        'orders': [10, 15, 20, 5, 30]
    })

    # 1. Test Valid group_by spec
    spec_groupby = {
        "operation": "group_by",
        "dimension": "region",
        "metric": "sales",
        "aggregation": "sum",
        "filters": {"orders": {"op": "gt", "value": 5}}
    }
    success, res_groupby, errors = AnalyticsEngine.execute_spec(df, spec_groupby)
    assert success
    assert res_groupby is not None
    assert len(errors) == 0
    # North: 100 + 200 = 300; South: 150 (since 5 is not gt 5, 50 is filtered out); East: 300
    assert res_groupby.loc[res_groupby['region'] == 'South', 'sales'].values[0] == 150.0

    # 2. Test Invalid column in spec
    spec_invalid_col = {
        "operation": "group_by",
        "dimension": "region_fake",
        "metric": "sales",
        "aggregation": "sum"
    }
    success_fake, res_fake, errors_fake = AnalyticsEngine.execute_spec(df, spec_invalid_col)
    assert not success_fake
    assert any("does not exist" in err for err in errors_fake)

    # 3. Test Invalid aggregation
    spec_invalid_agg = {
        "operation": "group_by",
        "dimension": "region",
        "metric": "sales",
        "aggregation": "invalid_agg"
    }
    success_agg, res_agg, errors_agg = AnalyticsEngine.execute_spec(df, spec_invalid_agg)
    assert not success_agg
    assert any("unsupported aggregation" in err.lower() for err in errors_agg)

    # 4. ResultValidator - Valid result
    val_success, val_errors = ResultValidator.validate_result(res_groupby, expected_columns=["region", "sales"])
    assert val_success
    assert len(val_errors) == 0

    # 5. ResultValidator - Missing expected column
    val_success, val_errors = ResultValidator.validate_result(res_groupby, expected_columns=["region", "fake_col"])
    assert not val_success
    assert any("missing" in err.lower() for err in val_errors)

    # 6. ResultValidator - Empty check
    empty_df = pd.DataFrame()
    val_success, val_errors = ResultValidator.validate_result(empty_df)
    assert not val_success
    assert any("empty" in err.lower() for err in val_errors)

    # 7. ResultValidator - Nan-only check
    nan_df = pd.DataFrame({"col1": [np.nan, np.nan, np.nan]})
    val_success, val_errors = ResultValidator.validate_result(nan_df)
    assert not val_success
    assert any("missing" in err.lower() for err in val_errors)

    # 8. ResultValidator - Inf check
    inf_df = pd.DataFrame({"col1": [1.0, np.inf, 2.0]})
    val_success, val_errors = ResultValidator.validate_result(inf_df)
    assert not val_success
    assert any("infinite" in err.lower() for err in val_errors)

    print("AnalyticsEngine & ResultValidator unit tests completed successfully!")

if __name__ == "__main__":
    test_analytics_engine_and_validator()
