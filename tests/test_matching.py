"""Matching does not depend on the operating system (#2).

`RouteBinding` used `fnmatch.fnmatch`, which applies `os.path.normcase`:
case-insensitive on Windows, case-sensitive on Linux and macOS. The same rules
routed differently depending on the host. These tests assert the same answer
on every OS, and that no path in the package calls `fnmatch.fnmatch`.
"""
import ast
import pathlib

import pytest

import nodus_router
from nodus_router import InboundContext, RouteBinding

PACKAGE = pathlib.Path(nodus_router.__file__).parent


@pytest.mark.parametrize(
    "binding, ctx",
    [
        (RouteBinding("a", channel_pattern="slack"), InboundContext(channel_id="SLACK")),
        (RouteBinding("a", peer_pattern="u1"), InboundContext(channel_id="slack", peer_id="U1")),
        (RouteBinding("a", role_pattern="admin"), InboundContext(channel_id="slack", roles=["Admin"])),
        (RouteBinding("a", thread_pattern="t*"), InboundContext(channel_id="slack", thread_id="T9")),
        # normcase on Windows also made "/" and "\" the same character.
        (RouteBinding("a", peer_pattern="team/u1"), InboundContext(channel_id="slack", peer_id="team\\u1")),
    ],
)
def test_a_pattern_does_not_match_a_different_case_or_separator(binding, ctx):
    assert binding.matches(ctx) is False


def test_exact_case_and_wildcards_still_match():
    ctx = InboundContext(channel_id="slack", peer_id="U1", thread_id="T9", roles=["admin"])
    assert RouteBinding("a", channel_pattern="sl*", peer_pattern="U?",
                        role_pattern="admin", thread_pattern="T*").matches(ctx)


def test_no_matching_path_calls_fnmatch_fnmatch():
    """Each field used to call `fnmatch.fnmatch` itself; one helper decides now."""
    calls = []
    for path in PACKAGE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("fnmatch", "filter")
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "fnmatch"):
                calls.append(f"{path.name}:{node.lineno}")
    assert calls == []
    assert any(PACKAGE.rglob("binding.py"))  # control: the scan saw the package
