"""Click helpers shared by the history and stream CLIs. Not part of the library API."""

from __future__ import annotations

import contextlib
import io
import logging
import sys
from collections.abc import Callable, Generator
from typing import Any, NoReturn, TextIO

import click
import niquests

from . import net
from .errors import SignalKError, api_error

logger = logging.getLogger("signalk_cli")

_CACHED_HOST = "signalk_cli.cached_host"  # click context meta key: the host came from the cache


class _Discard(io.StringIO):
    """Stands in for stderr under --bare, keeping the real one for errors."""

    def __init__(self, stderr: TextIO) -> None:
        super().__init__()
        self.stderr = stderr


class _ClickHandler(logging.Handler):
    """Send library log messages to stderr as plain text, like the CLI's own messages."""

    def emit(self, record: logging.LogRecord) -> None:
        click.echo(self.format(record), err=True)


def host_option[F: Callable[..., Any]](f: F) -> F:
    return click.option(
        "--host",
        default=None,
        envvar="SIGNALK_HOST",
        help="SignalK server base URL. http:// added if scheme omitted. Discovered via mDNS if omitted.",
    )(f)


def bare_option[F: Callable[..., Any]](f: F) -> F:
    return click.option(
        "--bare",
        is_flag=True,
        help="Suppress all informational messages, outputting data only. Errors are still shown on stderr.",
    )(f)


@contextlib.contextmanager
def stderr_ctx(bare: bool) -> Generator[None]:
    """Route library log messages to stderr for one command, or discard all but errors if bare."""
    handler = _ClickHandler()
    previous_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        with contextlib.redirect_stderr(_Discard(sys.stderr)) if bare else contextlib.nullcontext():
            yield
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)


def echo_error(message: str, exc: BaseException | None = None) -> None:
    """Print an error to stderr, even if bare, followed by any notes on the exception."""
    stderr = sys.stderr.stderr if isinstance(sys.stderr, _Discard) else sys.stderr
    for line in (message, *(f"  {note}" for note in getattr(exc, "__notes__", ()))):
        click.echo(line, file=stderr)


def _add_option_hints(exc: SignalKError) -> None:
    """Note which command line options could fix a failed request."""
    ctx = click.get_current_context()
    if isinstance(exc.__cause__, niquests.ConnectionError):
        if ctx.meta.get(_CACHED_HOST):
            fix = "--no-cache to search again, or --host" if "no_cache" in ctx.params else "--host to give another"
            exc.add_note(f"This address was cached by an earlier search. Use {fix}.")
        else:
            exc.add_note("Check the address given by --host or SIGNALK_HOST.")
    elif "provider not found" in str(exc).lower():
        if not ctx.params.get("provider"):
            exc.add_note(
                "The default provider may have changed since it was cached. Use --no-cache to look it up again."
            )
        exc.add_note("Run `signalk_cli.history list-providers` to see the providers available.")


@contextlib.contextmanager
def exit_on_error(doing: str) -> Generator[None]:
    """Report a failed request as 'Error <doing>: <message>', with any notes, and exit 1."""
    try:
        yield
    except SignalKError as e:
        _add_option_hints(e)
        _fail(f"Error {doing}: {e}", e)
    except niquests.RequestException as e:  # failures mid-way through a streamed body
        _fail(f"Error {doing}: {api_error(e)}", e)


def _fail(message: str, exc: BaseException) -> NoReturn:
    echo_error(message, exc)
    sys.exit(1)


def resolve_host(host: str | None, no_cache: bool = False) -> str:
    """Return a normalised host URL, discovering via mDNS if none provided."""
    if host:
        return net.normalise_host(host)
    if not no_cache:
        cached = net.get_cached_host()
        if cached:
            click.echo(f"Using cached host: {cached}", err=True)
            if ctx := click.get_current_context(silent=True):
                ctx.meta[_CACHED_HOST] = True
            return cached
    if not net.mdns_available():
        raise click.UsageError(
            "No host specified and mDNS discovery unavailable (zeroconf not installed). Use --host or set SIGNALK_HOST."
        )
    click.echo("No host specified — searching for SignalK via mDNS...", err=True)
    discovered = net.discover_host()
    if not discovered:
        raise click.UsageError("No SignalK server found via mDNS. Use --host or set SIGNALK_HOST.")
    click.echo(f"Discovered: {discovered}", err=True)
    if not no_cache:
        net.save_cached_host(discovered)
    return discovered
