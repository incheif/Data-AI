import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
import numpy as np
from core.data.profiler import DatasetProfiler

def test_dataset_profiler():
    # Create sample DataFrame
    data = {
        'age': [25, 30, np.nan, 45, 30],
        'salary': [50000, 60000, 70000, 80000, 60000],
        'city': ['New York', 'Paris', 'New York', None, 'Paris'],
        'date_joined': pd.to_datetime(['2020-01-01', '2021-06-15', '2019-11-20', '2022-03-01', '2021-06-15'])
    }
    df = pd.DataFrame(data)
    
    profile = DatasetProfiler.profile_dataframe(df)
    
    # Assert dimensions
    assert profile['rows'] == 5
    assert profile['columns'] == 4
    
    # Assert identified column groups
    assert 'age' in profile['numeric_columns']
    assert 'salary' in profile['numeric_columns']
    assert 'city' in profile['categorical_columns']
    assert 'date_joined' in profile['datetime_columns'] or 'date_joined' in profile['time_dimensions']
    
    # Assert statistics exist
    assert 'age' in profile['numeric_analysis']
    assert 'city' in profile['categorical_analysis']
    
    # Assert missing analysis
    assert 'age' in profile['missing_analysis']
    assert profile['missing_analysis']['age']['count'] == 1
    assert 'city' in profile['missing_analysis']
    assert profile['missing_analysis']['city']['count'] == 1
    
    # Assert duplicate counts
    assert profile['duplicate_rows'] == 1  # (30, 60000, 'Paris', '2021-06-15') is repeated twice
    
    # Assert quality flags are calculated
    assert len(profile['quality_flags']) > 0
    
    print("DatasetProfiler unit test completed successfully!")

if __name__ == "__main__":
    test_dataset_profiler()
