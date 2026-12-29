"""Exceptions raised by the signalk_cli library API."""

from __future__ import annotations

import contextlib
import re
from urllib.parse import urlsplit

import niquests

_OBJECT_REPR_RE = re.compile(r"<[^>]* object at 0x[0-9a-f]+>(?:: |, )?")


def api_error(exc: niquests.RequestException) -> str:
    """Return the most informative message from an API error response."""
    resp = getattr(exc, "response", None)
    if resp is not None:
        with contextlib.suppress(Exception):
            body = resp.json()
            return body.get("error") or body.get("message") or str(exc)
    return _connect_error(exc) or str(exc)


def _connect_error(exc: niquests.RequestException) -> str | None:
    """Return a plain message if no connection could be made, or None for any other failure.

    niquests' own message nests urllib3's exceptions, object addresses included.
    """
    reason = getattr(exc.args[0], "reason", None) if exc.args else None
    url = getattr(getattr(exc, "request", None), "url", None)
    if not isinstance(exc, niquests.ConnectionError) or not isinstance(reason, Exception) or not url:
        return None
    parts = urlsplit(url)
    server = f"{parts.scheme}://{parts.netloc.rpartition('@')[2]}"  # never show credentials
    cause = reason.__cause__
    detail = getattr(cause, "strerror", None) or str(cause or "") or _OBJECT_REPR_RE.sub("", str(reason))
    return f"Could not connect to {server}: {detail}"


class SignalKError(Exception):
    """A request to a SignalK server failed.

    Suggestions for fixing it, if there are any, are added as notes
    (`__notes__`), which Python shows at the end of a traceback.

    Attributes:
        status_code: HTTP status of the failed response, or None if the
            server couldn't be reached.
    """

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code

    @classmethod
    def from_request(cls, exc: niquests.RequestException) -> SignalKError:
        """Wrap a niquests exception, using the server's error message if it sent one."""
        resp = getattr(exc, "response", None)
        status = getattr(resp, "status_code", None)
        err = cls(api_error(exc), status_code=status if isinstance(status, int) else None)
        if _connect_error(exc):
            err.add_note("Is the server running, and reachable from here?")
        elif status in (401, 403):
            err.add_note(
                "The server requires a login. Allow read-only access in its security settings, "
                "or use the Python API with a session that has credentials."
            )
        return err
