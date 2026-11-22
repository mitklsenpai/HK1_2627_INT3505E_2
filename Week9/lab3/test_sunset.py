from datetime import datetime, timedelta, timezone

from flask import Flask

from sunset import deprecate_at


def test_sunset_preserves_live_response_and_skips_retired_handler(caplog):
    app = Flask(__name__)
    now = datetime.now(timezone.utc)
    replacement = "/api/v2/users"

    @app.get("/live")
    @deprecate_at(now + timedelta(days=1), replacement)
    def live():
        return {"id": 1}, 200, {"X-Original": "preserved"}

    @app.get("/retired")
    @deprecate_at(now - timedelta(days=1), replacement)
    def retired():
        raise AssertionError("Retired handler ran")

    client = app.test_client()
    response = client.get("/live")
    assert response.status_code == 200
    assert response.headers["X-Original"] == "preserved"
    assert response.headers["Sunset"].endswith(" GMT")
    assert response.headers["Deprecation"] == "true"
    assert response.headers["Link"] == f'<{replacement}>; rel="successor-version"'

    response = client.get("/retired")
    assert response.status_code == 410
    assert response.json["use_instead"] == replacement
    assert "deprecated_call /live" in caplog.text
    assert "deprecated_call /retired" in caplog.text
