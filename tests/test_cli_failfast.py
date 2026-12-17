"""CLI 失败必须非零退出（2026-12 双 P1 静默失败回归防护）。

背景：run_screen / run_strategy_rebalance 过去在数据源异常时只打印错误再
return，CLI 退出码仍是 0；cron bat 又无条件打印 done，导致 12-01 调仓与
12-04/12-11 分红周报连续失败却无人发现。
"""
import pytest

from ashare_monitor import main as cli_main


def test_run_screen_source_failure_exits_nonzero(monkeypatch):
    import ashare_monitor.screen as scr

    def _boom(**kwargs):
        raise RuntimeError("simulated source down")

    monkeypatch.setattr(scr, "screen_dividend", _boom)
    with pytest.raises(SystemExit) as e:
        cli_main.run_screen("dividend", None, 3, 3.0, None, None)
    assert e.value.code == 2


def test_run_screen_no_hits_exits_nonzero(monkeypatch):
    import ashare_monitor.screen as scr

    monkeypatch.setattr(scr, "screen_dividend", lambda **kwargs: [])
    with pytest.raises(SystemExit) as e:
        cli_main.run_screen("dividend", None, 3, 3.0, None, None)
    assert e.value.code == 2


def test_rebalance_source_failure_exits_nonzero(monkeypatch):
    import ashare_monitor.strategy as st

    def _boom(**kwargs):
        raise RuntimeError("simulated source down")

    monkeypatch.setattr(st, "dividend_strategy", _boom)
    with pytest.raises(SystemExit) as e:
        cli_main.run_strategy_rebalance("dividend", None, 100_000.0,
                                        10, 3.0, True)
    assert e.value.code == 2
