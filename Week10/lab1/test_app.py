from app import app


def test_health_and_orders():
    client = app.test_client()
    assert client.get("/health").json == {"status": "ok"}
    assert client.post("/orders", json={"quantity": 2}).status_code == 201
    assert client.post("/orders", json={"quantity": 0}).status_code == 400
