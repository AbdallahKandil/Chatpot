from fastapi.testclient import TestClient

from app.main import app


def test_login_is_required(make_client) -> None:
    anonymous = TestClient(app)
    assert anonymous.get("/documents").status_code == 401


def test_users_cannot_see_each_other(make_client) -> None:
    alice = make_client("alice@example.com")
    bob = make_client("bob@example.com")
    chat = alice.post("/conversations").json()["id"]
    alice.post(f"/conversations/{chat}/messages", json={"content": "secret"})

    assert len(alice.get(f"/conversations/{chat}/messages").json()) == 2
    assert bob.get(f"/conversations/{chat}/messages").status_code == 404
    assert bob.post(f"/conversations/{chat}/messages", json={"content": "hi"}).status_code == 404
