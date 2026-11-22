import hashlib
import logging
from datetime import datetime, timedelta, timezone

from flask import current_app, request

from handlers import v1_create_order, v2_create_order


log = logging.getLogger("gateway")
V2_COHORTS = {"beta", "internal"}
V2_FORCE_ACCOUNTS = {"acct_42", "acct_99"}


def route_to_v2(body):
    cohort = request.headers.get("X-Cohort", "").lower()
    if cohort in V2_COHORTS:
        return True

    account_id = body["account_id"]
    if account_id in V2_FORCE_ACCOUNTS:
        return True

    bucket = int(hashlib.md5(account_id.encode(), usedforsecurity=False).hexdigest(), 16) % 100
    return bucket < current_app.config["V2_PERCENT"]


def dispatch(body):
    rollout_at = current_app.config["V2_FULL_ROLLOUT_AT"]
    if current_app.config["V2_PERCENT"] == 100 and rollout_at is not None:
        if datetime.now(timezone.utc) >= rollout_at + timedelta(days=30):
            log.warning("v1_archived: v2 rollout reached 100%% at %s", rollout_at.isoformat())
            return "v2", v2_create_order(body)

    if route_to_v2(body):
        return "v2", v2_create_order(body)
    return "v1", v1_create_order(body)
