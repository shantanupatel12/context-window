import pytest

@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """Tests are offline and never overwrite your saved traces."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
