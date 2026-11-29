import os, sys, tempfile, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

@pytest.fixture(autouse=True, scope="module")
def fresh_db():
    """Each test file starts with an empty ledger file."""
    import store
    store.DB_PATH = os.path.join(tempfile.mkdtemp(), "t.db")
    yield
