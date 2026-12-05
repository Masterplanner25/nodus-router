# nodus-router — Claude instructions

## What this is, and where it sits

Routes an inbound message to an agent and a session scope: `InboundContext`,
`RouteBinding` (fnmatch patterns on channel, peer, role and thread, plus a `priority`),
`RoutingTable`, and `RouteResolver`, which returns a `RouteMatch` (`agent_id`,
`session_key`, `binding`) and falls back to `default_agent_id`. Published to **PyPI** as
`nodus-router`. One required dependency, `nodus-session>=0.1.1` (which requires
`nodus-state`); it was an optional extra through 0.1.0.

How it relates to Nodus:

- It does **not** depend on `nodus-lang` and is **not** a registered dependent (not in
  `tools/nodus_lang_dependents.json` in `C:\dev\Coding Language`).
- **`RouteMatch.session_key` comes from nodus-session**, which takes it from nodus-state.
  There is no fallback class any more (see Rules).
- `C:\dev\claw` declares `nodus-router>=0.1.0`.

## Running and testing

```powershell
cd C:\dev\nodus-router
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
```

The language's `.venv` has this package, nodus-session and nodus-state installed editable.
**There is no CI in this repo**: a local run is the only check before merge. Ruff is not
configured and runs nowhere; `ruff check .` currently reports unused imports in `tests/`.

## Rules: where the docs and the code disagree

The code and tests are the behaviour; `README.md`, `CHANGELOG.md` and `CONTRIBUTING.md`
contradict them in three places. Checked 2026-12-05. Do not "fix" the code to match the
prose without deciding which is intended; a change either way alters routing for
existing tables.

- **Priority: lower value wins.** `RoutingTable` sorts ascending (`table.py`), the
  `RouteBinding` docstring says "Lower values are evaluated first", and
  `tests/test_router.py::test_table_sorted_by_priority` pins it. The README, CHANGELOG
  0.1.0 entry and CONTRIBUTING all say higher priority is evaluated first.
- **The method is `RoutingTable.bindings()`.** The README and CHANGELOG name
  `list_bindings()`, which does not exist.
- **The default fallback's `binding` is not `None`.** The resolver returns a synthetic
  `RouteBinding` for the default agent with `priority=999`; the CHANGELOG says `None`.

Two more that are behaviour, not prose:

- **Matching uses `fnmatch.fnmatch`, which applies `os.path.normcase`**: case-insensitive
  on Windows, case-sensitive on Linux and macOS. On this machine a binding for `"slack"`
  matches channel `"SLACK"`; on a Linux host it would not. Tests run here cannot catch a
  case-sensitivity regression. `fnmatch.fnmatchcase` is the platform-independent form.
- **Never reintroduce a stand-in `SessionKey`.** Through 0.1.0 `resolver.py` had one for
  when nodus-session was absent. It dropped `thread` (every thread of a channel shared a
  session), and it accepted a peer and a thread together. The real `SessionKey` refuses
  that, so with nodus-session installed `resolve()` raised `ValueError` on every threaded
  message, and nothing noticed because nobody tested with the real class and both fields.
- **A key is thread-scoped or peer-scoped, never both.** `_build_session_key` picks the
  thread when `thread_id` is set. `SessionKey` also refuses `!` and `:` in any id, so such
  an id makes `resolve()` raise.

## Version: one place

`pyproject.toml` (`version =`). There is no `__version__` and no test pins it. `README.md`
and `llms.txt` carry a status line naming the version; update them when releasing.

## Release

Published on PyPI by hand; no tags or GitHub releases exist for past versions.

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] — date`; bump `pyproject.toml`.
2. Run the suite. PR to `main` and merge it (`main` requires a PR).
3. Clear `dist/` and `build/` (they hold older builds), then `python -m build` from a clean
   tree and `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_router-X.Y.Z*`. The account-scoped token lives in
   `~/.pypirc`. **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
6. Confirm with `python -m pip install nodus-router==X.Y.Z` in a fresh venv. PyPI's JSON
   API and simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`**, and merging requires a PR. Branch, PR, the user merges.
- Commit with the `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>`
  trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge, even
  after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
