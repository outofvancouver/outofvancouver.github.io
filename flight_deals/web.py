"""JSON requests whose errors never reveal the URL, which can hold a secret."""

import json
import urllib.request
from http.client import HTTPException
from urllib.error import HTTPError

TIMEOUT_SECONDS = 90


class RequestError(Exception):
    pass


def request_json(url, data=None):
    try:
        with urllib.request.urlopen(url, data, timeout=TIMEOUT_SECONDS) as response:
            return json.load(response)
    except HTTPError as err:
        raise RequestError(f"HTTP {err.code}: {_error_detail(err)}") from None
    except (OSError, HTTPException, ValueError) as err:
        raise RequestError(type(err).__name__) from None


def _error_detail(err):
    """SerpApi explains failures in "error" and Telegram in "description"."""
    try:
        body = json.load(err)
        return body.get("error") or body.get("description") or err.reason
    except (OSError, ValueError, AttributeError):
        return err.reason
