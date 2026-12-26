<!-- hq:begin -->
<!-- Generated in rhizomatics/hq (lines/signalk/agents.md) and copied in by sync-admin: change it there, never here. -->

This repo is a Rhizomatics product on the [SignalK line](https://hq.rhizomatics.org.uk/lines/signalk/), run from
[Rhizomatics HQ](https://hq.rhizomatics.org.uk/). HQ's policies are the rules here, and this file adds only what is
particular to the repo. Read the policies a task touches before starting it:

- [Development](https://hq.rhizomatics.org.uk/policies/development/): How a change to a product is made and checked:
  recorded decisions first, tests, a running instance, the standard commands.
- [Design](https://hq.rhizomatics.org.uk/policies/design/): RFCs, design principles and roadmaps in each product repo's
  `docs/`, where decisions are written down, and pull requests checked against them.
- [Agent instructions](https://hq.rhizomatics.org.uk/policies/agent_instructions/): One AGENTS.md at each repo's root:
  HQ's block, then only what is particular to the repo. No CLAUDE.md, symlinks or copied agents.
- [SignalK Alignment](https://hq.rhizomatics.org.uk/policies/signalk-alignment/): SignalK plugins as exemplary citizens:
  TypeScript, npm release conventions, tested across six months of releases.
- [SignalK Versions](https://hq.rhizomatics.org.uk/policies/signalk_versions/): Support a rolling six months of
  signalk-server releases, and the Node versions they need.
- See also the [SignalK strategy](https://hq.rhizomatics.org.uk/strategies/signalk/) for where the line is heading, and
  [every policy](https://hq.rhizomatics.org.uk/policies/).

Standard commands ([Development](https://hq.rhizomatics.org.uk/policies/development/#standard-commands)); below, this
file lists any that differ:

- Install, as CI does: `uv sync --all-extras --dev`
- Run the tests: `uv run pytest`
- Lint and fix: `uv run ruff check --fix`
- Format: `uv run ruff format`
- Type check: `uv run mypy <package>`, `uv run ty check`
- Spell check: `uv run codespell`
- Every pre-commit hook on staged files: `prek run`
- Build the docs without a server: `uv run --group docs properdocs build`
- Check each integration module's coverage, after the tests (Home Assistant components): `mise run coverage-modules`
- Refresh dependencies and tools: `mise run refresh`

<!-- hq:end -->

## SignalK CLI

A Python library and command-line tool, on PyPI, for the SignalK v2 History API (`signalk_cli.history`) and the v1
Streaming delta API (`signalk_cli.stream`), exporting CSV, JSON or Apache Arrow Feather.

Two promises shape changes here:

- **No pyarrow dependency.** Tables are built with nanoarrow and handed to dataframe libraries through the Arrow
  PyCapsule interface; pyarrow is only the optional `feather` extra. `tests/test_dataframe_compat.py` guards this.
- **It installs in Pyodide**, where signalk-datalab-plugin's notebooks use it. Platform markers in `pyproject.toml`
  skip `zeroconf` there, so mDNS discovery must stay optional.

Tests mock HTTP, websocket and mDNS, with representative API payloads in `tests/conftest.py`. To try a change against
a real server, run the CLI with `--host` or `SIGNALK_HOST`, such as
`uv run signalk_cli.history list-providers --host my-boat.local:3000`.
