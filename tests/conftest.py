import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Force mock mode for the entire test session -- no API keys required.
os.environ["FOTOOWL_LLM_MODE"] = "mock"
os.environ["FOTOOWL_ATTEMPT_RENDER"] = "0"

SAMPLE_IMAGE_DIR = os.path.join(os.path.dirname(__file__), "..", "sample_input_images")


@pytest.fixture(scope="session", autouse=True)
def seed_rag_once():
    """Ensure the Chroma collections exist before any test runs."""
    from src.rag.vectorstore import seed_all

    seed_all(force=False)
    yield


@pytest.fixture
def image_dir():
    return SAMPLE_IMAGE_DIR
