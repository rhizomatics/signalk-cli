# CLAUDE.md

Guidance for coding agents working in this repository. `AGENTS.md` is a link to this file.

## Project Context

SignalK CLI is a Python library and command line tool, published to PyPI, for the SignalK v2
History API (`signalk_cli.history`) and the v1 Streaming delta API (`signalk_cli.stream`), exporting
CSV, JSON or Apache Arrow Feather.

Two promises shape changes here:

- **No pyarrow dependency.** Tables are built with nanoarrow and handed to dataframe libraries
  through the Arrow PyCapsule interface; pyarrow is only the optional `feather` extra.
  `tests/test_dataframe_compat.py` guards this.
- **It installs in Pyodide**, where signalk-datalab-plugin's notebooks use it. Platform markers in
  `pyproject.toml` skip `zeroconf` there, so mDNS discovery must stay optional.

The project uses Ruff for formatting and linting, uv for dependency management, mypy and ty for type
checking, pytest for testing, codespell for spell checking and bandit for security lint.

Documentation uses properdocs with the MaterialX theme and is published to GitHub Pages at
signalk-cli.rhizomatics.org.uk.

## Layout

- `src/signalk_cli/history/`, `stream/` - per API: `api.py` the Python API, `cli.py` the Click CLI,
  `output.py` the writers.
- `src/signalk_cli/net.py` - server discovery (mDNS) and the on-disk host cache.
- `src/signalk_cli/_arrow.py` - the nanoarrow table; `_cli.py` - shared Click helpers (not public API).

## Testing

Tests need no SignalK server or network: HTTP, websocket and mDNS calls are mocked, with
representative API payloads in `tests/conftest.py`. To try a change against a real server, run the
CLI with `--host` or `SIGNALK_HOST`, e.g.
`uv run signalk_cli.history list-providers --host my-boat.local:3000`.

## Project Commands

- `uv sync --all-extras --dev` - install, as CI does
- `uv run pytest tests` - run tests
- `uv run ruff check --fix` - lint and auto-fix
- `uv run ruff format` - format code
- `uv run mypy src` - type check (the prek hook also runs ty)
- `uv run codespell` - spell check
- `prek run` - check all staged files
- `uv run --group docs properdocs build` - build the documentation without starting a server
