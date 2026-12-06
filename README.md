# nodus-router

**Route inbound context to agent + session scope via fnmatch binding rules.**

Maps channel/peer/thread patterns to agent IDs with priority-ordered binding
rules. Resolves inbound messages to a `RouteMatch` containing the agent ID,
a `SessionKey`, and the matched binding. Pure Python; its one dependency is
`nodus-session`, whose `SessionKey` (from `nodus-state`) is the session identity.

> **Status:** v0.2.0 — published on [PyPI](https://pypi.org/project/nodus-router/).

---

## Install

```bash
pip install nodus-router
```

---

## What it provides

| Component | Purpose |
|---|---|
| `InboundContext` | Inbound message context: channel, peer, thread, roles, metadata |
| `RouteBinding` | fnmatch patterns (channel, peer, role, thread) → agent_id, with a priority (lower first) |
| `RoutingTable` | Thread-safe ordered list of `RouteBinding` objects |
| `RouteResolver` | Evaluates table, returns `RouteMatch` (with default fallback) |
| `RouteMatch` | Resolved agent_id, `SessionKey`, and matched binding |

---

## Quick start

```python
from nodus_router import InboundContext, RouteBinding, RoutingTable, RouteResolver

table = RoutingTable()
table.add(RouteBinding(
    channel_pattern="slack",
    peer_pattern="*",
    agent_id="general-agent",
    priority=20,
))
table.add(RouteBinding(
    channel_pattern="slack",
    peer_pattern="U123*",
    agent_id="vip-agent",
    priority=10,   # lower value is evaluated first, so this wins
))

resolver = RouteResolver(table, default_agent_id="fallback-agent")

ctx = InboundContext(channel_id="slack", peer_id="U123456", thread_id=None)
match = resolver.resolve(ctx)

print(match.agent_id)        # the resolved agent
print(match.session_key)     # the SessionKey, printed in its string form
print(match.binding)         # the matched RouteBinding
```

```
vip-agent
vip-agent!channel:slack!peer:U123456
RouteBinding(agent_id='vip-agent', channel_pattern='slack', peer_pattern='U123*', role_pattern='*', thread_pattern='*', priority=10)
```

---

## InboundContext

```python
from nodus_router import InboundContext

ctx = InboundContext(
    channel_id="slack",
    peer_id="U123456",
    thread_id="T789",    # optional
    roles=["user"],      # optional list of role strings
    metadata={},         # optional extra data
)
```

---

## RouteBinding

```python
from nodus_router import RouteBinding

binding = RouteBinding(
    channel_pattern="slack",   # fnmatch — "*" matches any channel
    peer_pattern="U123*",      # fnmatch — matches any peer starting with U123
    agent_id="vip-agent",
    priority=10,               # lower value evaluated first (default 0)
)
```

`role_pattern` (matched against any item in `ctx.roles`) and `thread_pattern`
are also available. Every pattern defaults to `"*"`. A non-`"*"` peer, role or
thread pattern does not match a context that has no peer, roles or thread.

Patterns use `fnmatch.fnmatchcase` — `*` matches any sequence, `?` matches one character.
**Matching is case-sensitive on every platform**: `"slack"` does not match `"Slack"`.

---

## RoutingTable

```python
from nodus_router import RoutingTable

table = RoutingTable()
table.add(binding)
table.remove(agent_id="vip-agent")
table.bindings()               # a copy, sorted by priority ascending
len(table)
```

`remove(agent_id)` removes every binding for that agent and returns how many
it removed. Bindings with equal priority keep the order they were added in.

Thread-safe — safe to add/remove from multiple threads.

---

## RouteResolver

```python
from nodus_router import RouteResolver

resolver = RouteResolver(
    table,
    default_agent_id="fallback-agent",  # used when no binding matches
)

match = resolver.resolve(ctx)
# match.agent_id    — resolved agent
# match.session_key — nodus-session's SessionKey (see below for its scope)
# match.binding     — the matched RouteBinding; on the default fallback, a
#                     synthetic RouteBinding(agent_id=default_agent_id, priority=999)
```

`default_agent_id` defaults to `"main"`.

---

## Session scope

`RouteMatch.session_key` is nodus-session's `SessionKey`, which is either
thread-scoped or peer-scoped:

- a message with a `thread_id` gets the thread's session, shared by everyone
  in that thread: `"agent!channel:slack!thread:T1"`;
- otherwise, the sender's session: `"agent!channel:slack!peer:U1"`.

`SessionKey` refuses `!` and `:` inside an id, so a peer, thread or channel id
containing either makes `resolve()` raise `ValueError`.

---

## Design

- **One dependency, `nodus-session`.** Session identity has one definition;
  a local stand-in for it is how two bugs here went unseen (0.1.1).
- **Priority ordering.** Bindings are sorted by `priority` ascending (lower
  value first); the first match wins.
- **Thread-safe.** `RoutingTable` uses `threading.Lock`.

---

## Development

```bash
pip install -e ".[dev]"
pytest tests/ -q
```

---

## License

MIT — see [LICENSE](LICENSE).
