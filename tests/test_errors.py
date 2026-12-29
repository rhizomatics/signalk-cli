"""Tests for errors.py — SignalKError and api_error."""

from typing import cast
from unittest.mock import MagicMock

import niquests
import pytest

from signalk_cli.errors import SignalKError, api_error


def test_from_request_uses_server_error_and_status():
    resp = MagicMock()
    resp.status_code = 404
    resp.json.return_value = {"error": "path not found"}
    exc = niquests.HTTPError("404 Client Error")
    exc.response = resp

    err = SignalKError.from_request(exc)

    assert str(err) == "path not found"
    assert err.status_code == 404


def test_from_request_without_response():
    err = SignalKError.from_request(niquests.ConnectionError("connection refused"))
    assert str(err) == "connection refused"
    assert err.status_code is None


def test_from_request_falls_back_when_body_not_json():
    resp = MagicMock()
    resp.status_code = 502
    resp.json.side_effect = ValueError("not json")
    exc = niquests.HTTPError("502 Bad Gateway")
    exc.response = resp

    err = SignalKError.from_request(exc)

    assert str(err) == "502 Bad Gateway"
    assert err.status_code == 502


def test_api_error_extracts_error_key():
    resp = MagicMock()
    resp.json.return_value = {"error": "path not found"}
    exc = MagicMock()
    exc.response = resp
    assert api_error(exc) == "path not found"


def test_api_error_extracts_message_key():
    resp = MagicMock()
    resp.json.return_value = {"message": "server error"}
    exc = MagicMock()
    exc.response = resp
    assert api_error(exc) == "server error"


def test_api_error_no_response():
    exc = MagicMock()
    exc.response = None
    cast(MagicMock, exc.__str__).return_value = "connection refused"
    assert api_error(exc) == "connection refused"


# ---------------------------------------------------------------------------
# No connection
# ---------------------------------------------------------------------------


class _MaxRetryError(Exception):
    """Stands in for urllib3's, which niquests wraps."""

    def __init__(self, reason: Exception) -> None:
        super().__init__("Max retries exceeded")
        self.reason = reason


def _connect_failure(url: str, reason: Exception, cause: Exception | None = None) -> niquests.ConnectionError:
    """Build the exception niquests raises when urllib3 can't connect."""
    reason.__cause__ = cause
    return niquests.ConnectionError(_MaxRetryError(reason), request=MagicMock(url=url))


@pytest.mark.parametrize(
    ("reason", "cause", "detail"),
    [
        ("ignored", ConnectionRefusedError(111, "Connection refused"), "Connection refused"),
        ("ignored", TimeoutError("timed out"), "timed out"),
        ("<urllib3.connection.HTTPConnection object at 0x7f24>: Failed to connect", None, "Failed to connect"),
    ],
)
def test_from_request_not_connected(reason, cause, detail):
    exc = _connect_failure("http://boat.local:3000/signalk/v2/api/history/paths?from=x", Exception(reason), cause)

    err = SignalKError.from_request(exc)

    assert str(err) == f"Could not connect to http://boat.local:3000: {detail}"
    assert err.status_code is None
    assert err.__notes__ == ["Is the server running, and reachable from here?"]


def test_from_request_not_connected_hides_credentials():
    exc = _connect_failure("http://user:secret@boat:3000/x", Exception("refused"))
    assert str(SignalKError.from_request(exc)) == "Could not connect to http://boat:3000: refused"


@pytest.mark.parametrize("status", [401, 403])
def test_from_request_login_required_note(status):
    exc = niquests.HTTPError("denied", response=MagicMock(status_code=status))
    assert "requires a login" in SignalKError.from_request(exc).__notes__[0]


def test_from_request_other_errors_have_no_notes():
    exc = niquests.HTTPError("bad", response=MagicMock(status_code=400))
    assert not hasattr(SignalKError.from_request(exc), "__notes__")
