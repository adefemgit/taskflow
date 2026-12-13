import os

# Use a separate throwaway database for tests, set BEFORE the app is imported.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_list_task():
    response = client.post("/tasks", json={"title": "Write tests"})
    assert response.status_code == 201
    task = response.json()
    assert task["title"] == "Write tests"
    assert task["done"] is False

    titles = [t["title"] for t in client.get("/tasks").json()]
    assert "Write tests" in titles


def test_complete_task():
    task_id = client.post("/tasks", json={"title": "Finish me"}).json()["id"]
    response = client.patch(f"/tasks/{task_id}/done")
    assert response.status_code == 200
    assert response.json()["done"] is True


def test_delete_task():
    task_id = client.post("/tasks", json={"title": "Delete me"}).json()["id"]
    assert client.delete(f"/tasks/{task_id}").status_code == 204
    assert client.delete(f"/tasks/{task_id}").status_code == 404


def test_missing_task_returns_404():
    assert client.patch("/tasks/999999/done").status_code == 404
