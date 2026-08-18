from abc import ABC, abstractmethod
from typing import Optional, Any, Dict

class LLMProvider(ABC):
    """
    Abstract Base Class for LLM providers.
    Isolates the rest of the application from specific SDK dependencies.
    """
    @abstractmethod
    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        """Generates raw text from a prompt."""
        pass

    @abstractmethod
    def generate_json(self, prompt: str, system_instruction: Optional[str] = None) -> Dict[str, Any]:
        """Generates structured JSON data conforming to requirements."""
        pass
