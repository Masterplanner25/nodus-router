# Contributing to nodus-router

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-router.git
cd nodus-router
pip install -e ".[dev]"
```

`nodus-session` is a required dependency, so `RouteMatch.session_key` is
always the real `SessionKey`, in tests as in use.

## Running tests

```bash
pytest tests/ -q
```

## Code style

- Python 3.11+
- `nodus-session` is required. Do not add a stand-in `SessionKey` for when it
  is absent: the one that existed hid a crash on every threaded message
- `RoutingTable` is thread-safe — use `threading.Lock` for any new state
- Priority ordering: lower `priority` value = evaluated first (ascending sort),
  pinned by `tests/test_router.py::test_table_sorted_by_priority`

## Submitting changes

1. Fork the repo and create a branch from `main`
2. Add tests for any new behaviour
3. Ensure `pytest tests/ -q` passes
4. Open a pull request with a description of what changes and why
