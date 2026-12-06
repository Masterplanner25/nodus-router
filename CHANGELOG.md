# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.2.0] — 2026-12-05

**Pattern matching is case-sensitive on every platform** (#2). On Windows a
binding for `"slack"` used to match channel `"SLACK"`; it no longer does. On
Linux and macOS nothing changes.

**`nodus-session` is now a required dependency** (`>=0.1.1`, which brings
`nodus-state`). Threaded messages now route; see Fixed.

**Session keys can change, so this is a minor.** An install without
nodus-session used the stand-in, which keyed every thread-only message of an
agent as the bare agent id (`"main"`). Those messages now get
`"main!channel:<channel>!thread:<thread>"`, so a session stored under the old
key is not found again. Peer-scoped keys are unchanged.

### Fixed

- **#2: Route matching depended on the operating system.** `RouteBinding` used
  `fnmatch.fnmatch`, which normalises case (and `/` vs `\`) through
  `os.path.normcase`: case-insensitive on Windows, case-sensitive elsewhere.
  Every pattern now goes through one helper using `fnmatch.fnmatchcase`.
- **`resolve()` raised `ValueError` for every message with both a sender and a
  thread.** It built `SessionKey(peer=..., thread=...)`, which the real
  `SessionKey` refuses. A message with a `thread_id` is now thread-scoped,
  shared by the thread; without one it is scoped to its sender.
- **Without nodus-session, every thread of a channel shared one session.** The
  stand-in `SessionKey` used when nodus-session was absent dropped `thread`
  from `to_string()`, and accepted a peer and a thread together, which is
  how the crash above went unseen. The stand-in is gone; nodus-session is
  required.

---

## [0.1.0] — 2026-05-31

Initial release.

(Corrected on 2026-12-05 to match the code that shipped. The original entry
said a higher `priority` is evaluated first, named a `list_bindings()` method
and said the fallback's `binding` is `None`; 0.1.0's code sorts ascending, has
`bindings()`, and returns a synthetic binding.)

### Added

- **`InboundContext`** — inbound message context. Fields: `channel_id`,
  `peer_id`, `thread_id` (optional), `roles` (list, default `[]`),
  `metadata` (dict, default `{}`).

- **`RouteBinding`** — fnmatch pattern → agent mapping. Fields:
  `agent_id`, `channel_pattern`, `peer_pattern`, `role_pattern`,
  `thread_pattern` (each default `"*"`), `priority` (int, default 0,
  lower = evaluated first).

- **`RoutingTable`** — thread-safe ordered binding registry. `add(binding)`,
  `remove(agent_id)`, `bindings()` (a copy, sorted by priority ascending), `len`.

- **`RouteMatch`** — resolved route. Fields: `agent_id`, `session_key`
  (`SessionKey` from nodus-session if installed, else fallback dataclass),
  `binding` (the matched `RouteBinding`; when the default fallback was used,
  a synthetic `RouteBinding` for `default_agent_id` with `priority=999`).

- **`RouteResolver`** — evaluates `RoutingTable` against `InboundContext`.
  `resolve(ctx)` → `RouteMatch`. Uses `fnmatch` for pattern matching; the
  first binding in priority order whose channel, peer, role and thread
  patterns all match wins. Falls back to `default_agent_id` (default `"main"`)
  when no binding matches.

- **`nodus-session` optional integration** — `RouteMatch.session_key` uses
  `nodus_session.SessionKey` when installed; falls back to an inline dataclass
  with identical fields when absent (`try/except ImportError`).

- **18 tests** in `tests/test_router.py`.

- **No required dependencies** — pure stdlib (`fnmatch`, `threading`,
  `dataclasses`). `nodus-session` is an optional extra.

[0.2.0]: https://github.com/Masterplanner25/nodus-router/releases/tag/v0.2.0
[0.1.0]: https://pypi.org/project/nodus-router/0.1.0/
