import os

import pytest

os.environ["MOCK_FIRST_TOKEN_SECONDS"] = "0"
os.environ["MOCK_TOKENS_PER_SECOND"] = "100000"
os.environ["MOCK_ANSWER_TOKENS"] = "5"

from starlette.testclient import TestClient

from app import app


@pytest.fixture
def client() -> TestClient:
    """The mock app served in-process, answering without delays."""
    return TestClient(app=app)
