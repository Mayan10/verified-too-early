from __future__ import annotations

import asyncio

import pytest
from textual.widgets import DataTable, TabbedContent

from verified_too_early.cli import demo, main
from verified_too_early.config import RESULTS_DIR
from verified_too_early.dashboard import Dashboard


def test_dashboard_headless_tabs_and_replay() -> None:
    async def exercise() -> None:
        app = Dashboard(RESULTS_DIR)
        async with app.run_test(size=(120, 40)) as pilot:
            assert "What the simulation shows" in app._overview()
            app.query_one(TabbedContent).active = "replay-tab"
            await pilot.pause()
            await pilot.click("#advance-replay")
            assert app.replay_step == 2
            app.query_one(TabbedContent).active = "explorer-tab"
            await pilot.pause()
            assert app.query_one("#explorer-table", DataTable).row_count > 0
            assert "`toy` carries no direction" in app._audit_text()

    asyncio.run(exercise())


def test_demo_uses_saved_results(capsys: pytest.CaptureFixture[str]) -> None:
    assert demo() == 0
    output = capsys.readouterr().out
    assert "VERIFIED at observation" in output
    assert "claim fails at this scale" in output


def test_cli_requires_a_command() -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2
