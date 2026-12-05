"""Session scope from a route, against the real SessionKey.

Through 0.1.0 the resolver built `SessionKey(peer=..., thread=...)` from every
message. The real class refuses both, so `resolve()` raised on every threaded
message from a sender. The stand-in used without nodus-session accepted both
and dropped `thread`, so every thread of a channel shared a session. Nothing
tested a context with both fields.
"""
import pathlib
import re
import subprocess
import sys
import textwrap

import nodus_session
import pytest

from nodus_router import InboundContext, RouteResolver, RoutingTable

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _resolve(**ctx):
    return RouteResolver(RoutingTable()).resolve(InboundContext(channel_id="slack", **ctx))


def test_a_threaded_message_from_a_sender_routes_to_the_threads_session():
    """`resolve()` raised ValueError here: peer and thread together."""
    match = _resolve(peer_id="U1", thread_id="T1")
    assert match.session_key.to_string() == "main!channel:slack!thread:T1"


def test_a_message_outside_a_thread_is_scoped_to_its_sender():
    assert _resolve(peer_id="U1").session_key.to_string() == "main!channel:slack!peer:U1"


@pytest.mark.parametrize(
    "a, b",
    [
        ({"peer_id": "U1", "thread_id": "T1"}, {"peer_id": "U1", "thread_id": "T2"}),
        ({"thread_id": "T1"}, {"thread_id": "T2"}),
        ({"peer_id": "U1"}, {"peer_id": "U2"}),
    ],
)
def test_distinct_conversations_get_distinct_sessions(a, b):
    assert _resolve(**a).session_key.to_string() != _resolve(**b).session_key.to_string()


def test_everyone_in_a_thread_shares_its_session():
    a = _resolve(peer_id="U1", thread_id="T1").session_key.to_string()
    b = _resolve(peer_id="U2", thread_id="T1").session_key.to_string()
    assert a == b


def test_the_key_is_nodus_sessions_sessionkey():
    assert isinstance(_resolve(peer_id="U1").session_key, nodus_session.SessionKey)


def test_without_nodus_session_the_import_fails_rather_than_using_a_stand_in():
    script = textwrap.dedent(
        """
        import sys

        class _Hide:
            def find_spec(self, name, path=None, target=None):
                if name == "nodus_session" or name.startswith("nodus_session."):
                    raise ModuleNotFoundError(f"No module named {name!r}", name=name)
                return None

        sys.meta_path.insert(0, _Hide())
        try:
            import nodus_router
        except ImportError as exc:
            print("REFUSED", exc.name)
        else:
            r = nodus_router.RouteResolver(nodus_router.RoutingTable())
            ctx = lambda t: nodus_router.InboundContext(channel_id="slack", thread_id=t)
            print("IMPORTED;", r.resolve(ctx("T1")).session_key.to_string(),
                  r.resolve(ctx("T2")).session_key.to_string())
        """
    )
    out = subprocess.run(
        [sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    assert out.stdout.strip() == "REFUSED nodus_session", out.stdout + out.stderr


def test_nodus_session_is_a_required_dependency():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    block = re.search(r"^dependencies = \[(.*?)\]", text, re.MULTILINE | re.DOTALL)
    assert block, "pyproject.toml has no top-level dependencies list"
    assert "nodus-session>=0.1.1" in re.findall(r'"([^"]+)"', block.group(1))
