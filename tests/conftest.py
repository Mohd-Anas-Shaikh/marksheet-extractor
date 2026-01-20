import pytest
import os

os.environ["OLLAMA_BASE_URL"] = "http://localhost:11434"
os.environ["LLM_MODEL"] = "gemma3:4b"
os.environ["API_KEY_ENABLED"] = "false"


@pytest.fixture(scope="session")
def test_settings():
    return {
        "OLLAMA_BASE_URL": "http://localhost:11434",
        "LLM_MODEL": "gemma3:4b",
    }
