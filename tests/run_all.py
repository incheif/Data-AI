import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import subprocess

def run_all_tests():
    test_files = [
        "tests/test_imports.py",
        "tests/test_profiler.py",
        "tests/test_planner.py",
        "tests/test_sandbox.py",
        "tests/test_analytics.py",
        "tests/test_visualization.py",
        "tests/test_dashboard.py",
        "tests/test_observability.py",
        "tests/test_sharing.py",
        "tests/test_exporter.py",
        "tests/test_api.py"
    ]
    
    all_success = True
    for test_file in test_files:
        print(f"\nRunning {test_file}...")
        res = subprocess.run([sys.executable, test_file], capture_output=True, text=True)
        if res.returncode == 0:
            print(f"[PASS] {test_file} passed.")
            print(res.stdout.strip())
        else:
            print(f"[FAIL] {test_file} failed with exit code {res.returncode}.")
            print("ERROR:")
            print(res.stderr.strip())
            all_success = False

    if all_success:
        print("\nALL TESTS PASSED!")
        sys.exit(0)
    else:
        print("\nSOME TESTS FAILED.")
        sys.exit(1)

if __name__ == "__main__":
    run_all_tests()
