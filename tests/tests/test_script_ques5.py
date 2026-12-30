"""scripts/ques5.tcl, the channel web-page generator.

`do_ques` rebuilds the page for every channel in `web_file` and re-arms its
own timer as its last statement, so any error before that also stops the
timer and the page is never refreshed again.

It used to end each channel with `unset nick file1 file2 dir fd1 fd2`.
`nick` is only created by the `foreach nick [chanlist $chan]` loop, which
is skipped while the bot is not on the channel (the "Oops" page), so that
case failed with `can't unset "nick": no such variable`. The cleanup is
gone: those are all locals of the proc.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import REPO_ROOT
from support.bridge_client import BridgeClient
from support.irc_helpers import drive_join_with_names, drive_registration
from support.mock_ircd import MockIrcd

CHAN = "#foober"
SCRIPT = REPO_ROOT / "scripts" / "ques5.tcl"


@pytest.fixture
def page(tcl_bridge: BridgeClient, tmp_path: Path) -> Path:
    """Load ques5.tcl with a web page configured for #foober; return its path."""
    tcl_bridge.eval_ok(f"channel add {CHAN}")
    tcl_bridge.eval_ok(f"source {SCRIPT}")
    html = tmp_path / "foober.html"
    # No ":lynx.html" part, so only the HTML 3.2 page is written.
    tcl_bridge.eval_ok(f"set web_file({CHAN}) {{{html}}}")
    return html


def test_do_ques_when_bot_is_not_on_the_channel(
    tcl_bridge: BridgeClient, page: Path
) -> None:
    """No IRC session: the bot is not on the channel, so the page says so."""
    tcl_bridge.eval_ok("do_ques")

    assert "Oops!" in page.read_text()
    # The timer is re-armed as the last step, so it only exists if do_ques
    # ran to the end.
    assert tcl_bridge.eval_ok("info exists web_timerid") == "1"


def test_do_ques_lists_the_nicks_on_the_channel(
    tcl_bridge: BridgeClient, mock_ircd: MockIrcd, page: Path
) -> None:
    drive_registration(mock_ircd)
    drive_join_with_names(mock_ircd, "@TestBot alice")

    tcl_bridge.eval_ok("do_ques")

    html = page.read_text()
    assert "alice" in html
    assert "Oops!" not in html
    assert tcl_bridge.eval_ok("info exists web_timerid") == "1"
