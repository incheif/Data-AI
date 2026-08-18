import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

def test_imports():
    print("Importing DataProcessor...", flush=True)
    from core.data.processor import DataProcessor
    print("Importing LLMInterface...", flush=True)
    from infrastructure.llm.gemini import LLMInterface
    print("Importing Visualizer...", flush=True)
    from core.visualization.renderer import Visualizer
    print("Importing MLEngine...", flush=True)
    from core.ml.engine import MLEngine
    print("Importing EDAAnalyzer...", flush=True)
    from core.analytics.eda import EDAAnalyzer
    print("Importing AppSession...", flush=True)
    from app_state.session import AppSession
    print("All core and infrastructure modules imported successfully!", flush=True)

if __name__ == "__main__":
    test_imports()
