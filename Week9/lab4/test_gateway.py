from datetime import datetime, timedelta, timezone

from flask import Flask

from gateway import dispatch


def test_v1_archive_takes_effect_after_grace_period(caplog):
    app = Flask(__name__)
    now = datetime.now(timezone.utc)
    body = {"account_id": "acct_1"}

    with app.test_request_context("/orders"):
        app.config.update(V2_PERCENT=100, V2_FULL_ROLLOUT_AT=now - timedelta(days=29))
        assert dispatch(body)[0] == "v2"
        assert "v1_archived" not in caplog.text

        app.config["V2_FULL_ROLLOUT_AT"] = now - timedelta(days=31)
        assert dispatch(body)[0] == "v2"
        assert "v1_archived" in caplog.text

        app.config["V2_PERCENT"] = 5
        assert dispatch(body)[0] == "v1"
