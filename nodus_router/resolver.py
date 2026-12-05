"""RouteResolver — evaluate a RoutingTable and return a RouteMatch."""
from __future__ import annotations

from dataclasses import dataclass

from .binding import RouteBinding
from .context import InboundContext
from .table import RoutingTable

# Required, not optional. There used to be a stand-in class here for when
# nodus-session was absent. Its `to_string()` dropped `thread`, so every thread
# of a channel shared one session, and it accepted a peer and a thread together,
# which the real SessionKey refuses. That hid the crash `_build_session_key`
# had for every threaded message (see there).
from nodus_session import SessionKey as _SessionKey


@dataclass
class RouteMatch:
    """The result of route resolution.

    Attributes
    ----------
    agent_id:    The agent that should handle this context.
    session_key: The session key for this agent + context combination.
    binding:     The ``RouteBinding`` that produced this match.
    """

    agent_id: str
    session_key: "_SessionKey"
    binding: RouteBinding


def _build_session_key(agent_id: str, ctx: InboundContext) -> "_SessionKey":
    """Build a SessionKey from a route match and its context.

    A ``SessionKey`` is peer-scoped or thread-scoped, never both, and refuses
    both. A threaded message carries both a sender and a thread, so the thread
    wins: everyone in a thread shares that conversation, and a message outside
    any thread is scoped to its sender. Passing both used to raise ``ValueError``
    from ``resolve()`` on every threaded message.
    """
    if ctx.thread_id is not None:
        return _SessionKey(agent_id=agent_id, channel=ctx.channel_id, thread=ctx.thread_id)
    return _SessionKey(agent_id=agent_id, channel=ctx.channel_id, peer=ctx.peer_id)


class RouteResolver:
    """Evaluate the routing table and return the first match.

    Args:
        table:             The ordered routing table.
        default_agent_id:  Agent to use when no binding matches (default: ``"main"``).
    """

    def __init__(
        self,
        table: RoutingTable,
        default_agent_id: str = "main",
    ) -> None:
        self._table = table
        self._default_agent_id = default_agent_id

    def resolve(self, ctx: InboundContext) -> RouteMatch:
        """Return the first matching ``RouteMatch`` for *ctx*.

        Falls back to *default_agent_id* when no binding matches.
        """
        for binding in self._table.bindings():
            if binding.matches(ctx):
                return RouteMatch(
                    agent_id=binding.agent_id,
                    session_key=_build_session_key(binding.agent_id, ctx),
                    binding=binding,
                )

        # Default fallback
        default_binding = RouteBinding(
            agent_id=self._default_agent_id,
            priority=999,
        )
        return RouteMatch(
            agent_id=self._default_agent_id,
            session_key=_build_session_key(self._default_agent_id, ctx),
            binding=default_binding,
        )
