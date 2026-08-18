import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
from infrastructure.sharing.sharing import SharingRepository

def test_sharing_repository():
    repo = SharingRepository()
    df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})

    # 1. Save Public Dashboard
    dash_config = {
        "title": "Public Analytics Overview",
        "components": []
    }
    dash_id = repo.save_dashboard(dash_config, df, passcode=None, dataset_name="sales.csv")
    assert dash_id is not None
    
    retrieved = repo.get_dashboard(dash_id)
    assert retrieved is not None
    config, requires_password, retrieved_df = retrieved
    assert config["title"] == "Public Analytics Overview"
    assert not requires_password
    assert not retrieved_df.empty
    assert retrieved_df.iloc[0]['a'] == 1
    
    # 2. Save Password Protected Dashboard
    protected_config = {
        "title": "Financial Report Q2",
        "components": []
    }
    protected_id = repo.save_dashboard(protected_config, df, passcode="secure123", dataset_name="finance.csv")
    
    retrieved_prot = repo.get_dashboard(protected_id)
    assert retrieved_prot is not None
    config_prot, requires_password_prot, retrieved_df_prot = retrieved_prot
    assert config_prot["title"] == "Financial Report Q2"
    assert requires_password_prot
    
    # Test passcode verification
    assert repo.verify_passcode(protected_id, "secure123")
    assert not repo.verify_passcode(protected_id, "wrong_pass")
    
    print("SharingRepository unit tests completed successfully!")

if __name__ == "__main__":
    test_sharing_repository()
