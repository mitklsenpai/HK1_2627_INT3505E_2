import logging
from datetime import datetime, timezone
from email.utils import format_datetime
from functools import wraps

from flask import make_response, request


log = logging.getLogger("sunset")


def deprecate_at(sunset_date, replacement=None):
    if sunset_date.utcoffset() is None:
        raise ValueError("Sunset date must include a UTC offset")
    sunset_date = sunset_date.astimezone(timezone.utc)
    sunset = format_datetime(sunset_date, usegmt=True)

    def decorate(handler):
        @wraps(handler)
        def wrapped(*args, **kwargs):
            log.warning("deprecated_call %s %s", request.path, request.remote_addr)
            if datetime.now(timezone.utc) >= sunset_date:
                return {"error": "gone", "sunset": sunset, "use_instead": replacement}, 410

            response = make_response(handler(*args, **kwargs))
            response.headers["Sunset"] = sunset
            response.headers["Deprecation"] = "true"
            if replacement:
                response.headers["Link"] = f'<{replacement}>; rel="successor-version"'
            return response

        return wrapped

    return decorate
