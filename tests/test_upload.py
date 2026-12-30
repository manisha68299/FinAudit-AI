from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_empty_file_is_rejected():
    res = client.post("/upload", files={"file": ("a.csv", b"")})
    assert res.status_code == 400
