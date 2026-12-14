"""Payload size limits (bonus 1, requirement SR-3, threat T3)."""

HUGE = "x" * 100_000


def test_huge_title_is_rejected_on_create(client):
    response = client.post("/tasks", json={"title": HUGE})
    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_huge_description_is_rejected_on_create(client):
    response = client.post("/tasks", json={"title": "Report", "description": HUGE})
    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_huge_title_is_rejected_on_update(client):
    created = client.post("/tasks", json={"title": "Report"}).json()

    response = client.patch(f"/tasks/{created['id']}", json={"title": HUGE})

    assert response.status_code == 422
    assert client.get(f"/tasks/{created['id']}").json()["title"] == "Report"
