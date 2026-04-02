import os
import pytest
from fastapi.testclient import TestClient

# Force in-memory store and stub LLM for tests
os.environ["VECTOR_STORE"] = "memory"
os.environ["LLM_PROVIDER"] = "stub"

# Set data dir: use /app/data in Docker, or relative path for local dev
if os.path.isdir("/app/data"):
    os.environ["DATA_DIR"] = "/app/data"
else:
    os.environ["DATA_DIR"] = os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "data"
    )

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    return TestClient(app)
