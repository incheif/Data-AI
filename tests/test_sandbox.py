import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
from infrastructure.execution.sandbox import SandboxExecutor

def test_sandbox_secure_execution():
    df = pd.DataFrame({
        'city': ['A', 'B', 'A', 'B'],
        'sales': [100, 200, 150, 250]
    })

    # Test Case 1: Valid Code
    valid_code = "result = df.groupby('city')['sales'].sum()"
    success, result, errors = SandboxExecutor.execute_code(valid_code, df)
    assert success
    assert result is not None
    assert result['A'] == 250
    assert len(errors) == 0

    # Test Case 2: Blocked Import
    malicious_import = """
import os
result = os.getcwd()
"""
    success, result, errors = SandboxExecutor.execute_code(malicious_import, df)
    assert not success
    assert any("forbidden" in err.lower() for err in errors)

    # Test Case 3: Blocked Builtin Call
    malicious_builtin = """
open("harmful.txt", "w").write("test")
result = "success"
"""
    success, result, errors = SandboxExecutor.execute_code(malicious_builtin, df)
    assert not success
    assert any("forbidden" in err.lower() for err in errors)

    # Test Case 4: File Write blocked
    malicious_write = """
df.to_csv("dangerous_output.csv")
result = "done"
"""
    success, result, errors = SandboxExecutor.execute_code(malicious_write, df)
    assert not success
    assert any("forbidden" in err.lower() for err in errors)

    # Test Case 5: Dunder Attribute Access blocked
    malicious_dunder = """
result = object.__subclasses__()
"""
    success, result, errors = SandboxExecutor.execute_code(malicious_dunder, df)
    assert not success
    assert any("forbidden" in err.lower() for err in errors)

    print("SandboxExecutor unit tests completed successfully!")

if __name__ == "__main__":
    test_sandbox_secure_execution()
