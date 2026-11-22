import os
from datetime import datetime

from flask import Flask, request

from gateway import dispatch


app = Flask(__name__)
app.config["V2_PERCENT"] = int(os.getenv("V2_PERCENT", "5"))
if not 0 <= app.config["V2_PERCENT"] <= 100:
    raise ValueError("V2_PERCENT must be between 0 and 100")

rollout_at = os.getenv("V2_FULL_ROLLOUT_AT")
app.config["V2_FULL_ROLLOUT_AT"] = datetime.fromisoformat(rollout_at) if rollout_at else None
if rollout_at and app.config["V2_FULL_ROLLOUT_AT"].tzinfo is None:
    raise ValueError("V2_FULL_ROLLOUT_AT must include a UTC offset")


@app.post("/orders")
def create_order():
    if not request.is_json:
        return {"error": "Content-Type must be application/json"}, 415
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return {"error": "JSON body must be an object"}, 400
    account_id = body.get("account_id")
    if not isinstance(account_id, str) or not account_id.strip():
        return {"error": "account_id must be a non-empty string"}, 400

    handler, result = dispatch(body)
    return result, 201 if handler == "v2" else 200, {"X-Order-Handler": handler}


if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5000")))
