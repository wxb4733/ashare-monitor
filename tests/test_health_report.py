# -*- coding: utf-8 -*-
"""scripts/health_report.py 纯函数单测（不触库、不联网）。"""
from datetime import date, datetime

from scripts.health_report import (last_friday_on_or_before, last_weekday_on_or_before, nav_points,
                                   tier, weekdays_between)


def test_weekdays_between_excludes_start_includes_end():
    got = weekdays_between(date(2026, 10, 21), date(2026, 10, 23))
    assert got == [date(2026, 10, 22), date(2026, 10, 23)]


def test_weekdays_between_skips_weekend():
    got = weekdays_between(date(2026, 10, 16), date(2026, 10, 19))
    assert got == [date(2026, 10, 19)]  # 10-17/18 周末跳过


def test_last_weekday_on_or_before_weekend():
    assert last_weekday_on_or_before(date(2026, 10, 24)) == date(2026, 10, 23)  # 周六→周五
    assert last_weekday_on_or_before(date(2026, 10, 25)) == date(2026, 10, 23)  # 周日→周五


def test_last_friday_on_or_before():
    # 2026-11-13 是周五；11-14 周六、11-16 周一的最近周五都应是 11-13
    assert last_friday_on_or_before(date(2026, 11, 13)) == date(2026, 11, 13)
    assert last_friday_on_or_before(date(2026, 11, 14)) == date(2026, 11, 13)
    assert last_friday_on_or_before(date(2026, 11, 16)) == date(2026, 11, 13)
    assert last_friday_on_or_before(date(2026, 11, 20)) == date(2026, 11, 20)


def test_nav_points_shape_and_values():
    nav = [["2026-01-05", 1.0], ["2026-01-06", 1.05], ["2026-01-07", 1.02]]
    lab, rng = nav_points(nav)
    pts = lab["polyline"].split()
    assert len(pts) == 3
    assert lab["peak_d"] == "2026-01-06" and lab["peak_v"] == "1.0500"
    assert lab["last_v"] == "1.0200"
    # y 越小净值越高：峰值 y 应小于终点 y
    assert float(pts[1].split(",")[1]) < float(pts[2].split(",")[1])
    assert rng["first_d"] == "2026-01-05"


def test_parse_watchlist_ignores_commented_examples(tmp_path, monkeypatch):
    """config.yaml 里的注释示例（# - code: "00700"）不应计入自选。"""
    import scripts.health_report as hr
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        'watchlist:\n'
        '  - code: "600519"\n'
        '    name: "贵州茅台"\n'
        '  - code: "01211"\n'
        '    name: "比亚迪股份"\n'
        '    market: hk\n'
        '  # 港股示例（5 位代码，market: hk）：\n'
        '  # - code: "00700"\n'
        '  #   name: "腾讯控股"\n'
        '  #   market: hk\n'
        'other: 1\n', encoding="utf-8")
    monkeypatch.setattr(hr, "CONFIG", cfg)
    got = hr.parse_watchlist()
    assert [w["code"] for w in got] == ["600519", "01211"]
    assert got[1]["market"] == "hk"
    # market 不得从后续条目串味：600519 未写 market，应默认 ashare 而非被后面的 hk 污染
    assert got[0]["market"] == "ashare"
    assert got[1]["name"] == "比亚迪股份"


def test_tier_boundaries():
    today = date(2026, 10, 23)
    assert tier("2026-10-21", today) == "fresh"   # 2 天
    assert tier("2026-10-08", today) == "mid"     # 15 天
    assert tier("2026-10-05", today) == "mid"     # 18 天（20 天边界内）
    assert tier("2026-10-01", today) == "stale"   # 22 天
    assert tier("2026-09-30", today) == "stale"   # 23 天
    assert tier(None, today) == "stale"


# --- 月度调仓语义检查（12-01 静默跳过 11 轮未被发现） ---
_RB_LOG = """=== 2026/11/01 15:45:00.83 paper-rebalance start ===
10 orders
=== 2026/11/01 15:45:03.49 paper-rebalance done ===
=== 2026/12/01 15:45:00.85 paper-rebalance start ===
push2 RemoteDisconnected; akshare failed
=== 2026/12/01 15:45:09.01 paper-rebalance done ===
"""


def test_rebalance_finding_silent_skip():
    import scripts.health_report as hr

    f = hr.rebalance_finding(0, _RB_LOG, date(2026, 12, 12),
                             datetime(2026, 12, 12, 8, 20))
    assert f and f["level"] == "warn"
    assert "2026/12/01" in f["title"] and "0 笔" in f["title"]
    assert hr.rebalance_last_start(_RB_LOG) == "2026/12/01"


def test_rebalance_finding_ok_with_orders():
    import scripts.health_report as hr

    assert hr.rebalance_finding(20, _RB_LOG, date(2026, 12, 12),
                                datetime(2026, 12, 12, 8, 20)) is None


def test_rebalance_finding_no_run_this_month():
    import scripts.health_report as hr

    log = _RB_LOG.split("=== 2026/12/01")[0]
    f = hr.rebalance_finding(0, log, date(2026, 12, 12),
                             datetime(2026, 12, 12, 8, 20))
    assert f and "本月未触发" in f["title"]


def test_rebalance_finding_before_due_time():
    import scripts.health_report as hr

    # 1 日 15:45 前不算到点
    assert hr.rebalance_finding(0, _RB_LOG, date(2026, 12, 1),
                                datetime(2026, 12, 1, 8, 20)) is None
