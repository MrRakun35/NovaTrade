"""Unit & regression tests for chart drawings, Fibonacci levels, and breakout alerts."""

from __future__ import annotations

from app.services.chart_drawings import (
    ChartDrawingService,
    check_trigger,
    classify_side,
    compute_target_levels,
)


def test_compute_target_levels_horizontal_and_fib():
    h_pts = [{"timestamp": 1700000000000, "value": 105.5}]
    assert compute_target_levels("horizontalStraightLine", h_pts) == (105.5, 105.5)
    assert compute_target_levels("priceLine", h_pts) == (105.5, 105.5)

    # klinecharts fibonacci formula: p1.value + (p0.value - p1.value) * ratio
    fib_pts = [
        {"timestamp": 1700000000000, "value": 200.0},
        {"timestamp": 1700003600000, "value": 100.0},
    ]
    assert compute_target_levels("ntFibonacci", fib_pts, target_kind="fib_level", fib_level=0.0) == (100.0, 100.0)
    assert compute_target_levels("ntFibonacci", fib_pts, target_kind="fib_level", fib_level=0.5) == (150.0, 150.0)
    lo, hi = compute_target_levels("ntFibonacci", fib_pts, target_kind="fib_level", fib_level=0.618)
    assert abs(lo - 161.8) < 1e-9 and abs(hi - 161.8) < 1e-9
    # Custom Fibonacci level 0.705
    lo_c, _ = compute_target_levels("ntFibonacci", fib_pts, target_kind="fib_level", fib_level=0.705)
    assert abs(lo_c - 170.5) < 1e-9


def test_compute_target_levels_trendline_segment_and_zone():
    pts = [
        {"timestamp": 1700000000000, "value": 100.0},
        {"timestamp": 1700010000000, "value": 200.0},
    ]
    # Midpoint interpolation
    lo, hi = compute_target_levels("straightLine", pts, eval_ts_ms=1700005000000)
    assert abs(lo - 150.0) < 1e-9 and abs(hi - 150.0) < 1e-9

    # Forward projection on straightLine vs rayLine vs segment bounds
    lo_fwd, _ = compute_target_levels("straightLine", pts, eval_ts_ms=1700020000000)
    assert abs(lo_fwd - 300.0) < 1e-9
    assert compute_target_levels("segment", pts, eval_ts_ms=1700020000000) == (None, None)
    assert compute_target_levels("rayLine", pts, eval_ts_ms=1699990000000) == (None, None)

    # Rectangle zones
    assert compute_target_levels("qdRectangle", pts, target_kind="zone_upper") == (200.0, 200.0)
    assert compute_target_levels("qdRectangle", pts, target_kind="zone_lower") == (100.0, 100.0)
    assert compute_target_levels("qdRectangle", pts, target_kind="zone_enter") == (100.0, 200.0)

    # Parallel channel
    ch_pts = [
        {"timestamp": 1700000000000, "value": 100.0},
        {"timestamp": 1700010000000, "value": 200.0},
        {"timestamp": 1700010000000, "value": 250.0},
    ]
    lo_ch, hi_ch = compute_target_levels("parallelStraightLine", ch_pts, target_kind="zone_enter", eval_ts_ms=1700005000000)
    assert abs(lo_ch - 150.0) < 1e-9 and abs(hi_ch - 200.0) < 1e-9


def test_cross_and_touch_trigger_logic():
    # First observation never triggers
    assert check_trigger("cross_above", None, "above", 99.0, 101.0, 100.0, 100.0) is False

    # Cross above
    assert check_trigger("cross_above", "below", "above", 99.0, 101.0, 100.0, 100.0) is True
    assert check_trigger("cross_above", "above", "below", 101.0, 99.0, 100.0, 100.0) is False

    # Cross below
    assert check_trigger("cross_below", "above", "below", 101.0, 99.0, 100.0, 100.0) is True
    assert check_trigger("cross_below", "below", "above", 99.0, 101.0, 100.0, 100.0) is False

    # Cross any
    assert check_trigger("cross_any", "above", "below", 101.0, 99.0, 100.0, 100.0) is True
    assert check_trigger("cross_any", "below", "above", 99.0, 101.0, 100.0, 100.0) is True

    # Zone touch / enter with tolerance
    side_in = classify_side(100.1, 100.0, 100.0, tolerance_pct=0.2)
    assert side_in == "inside"
    assert check_trigger("touch_or_enter", "above", side_in, 102.0, 100.1, 100.0, 100.0, tolerance_pct=0.2) is True


class _DummyConn:
    def __init__(self, rows_map=None):
        self.rows_map = rows_map or {}
        self.committed = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return _DummyCursor(self)

    def commit(self):
        self.committed = True


class _DummyCursor:
    def __init__(self, conn):
        self.conn = conn
        self.queries = []
        self.rowcount = 0
        self._last = None

    def execute(self, sql, params=None):
        self.queries.append((sql, params))
        if "UPDATE qd_chart_drawing_alerts" in sql:
            self._last = {"id": 9, "user_id": 1, "drawing_id": 7}
        elif "FROM qd_chart_drawing_alerts" in sql and "JOIN qd_chart_drawings" in sql:
            self._last = {
                "id": 9,
                "user_id": 1,
                "drawing_id": 7,
                "market": "BIST",
                "symbol": "THYAO",
                "exchange_id": "BIST",
                "market_type": "spot",
                "timeframe": "1H",
                "target_kind": "fib_level",
                "fib_level": 0.618,
                "condition": "cross_above",
                "evaluation_mode": "realtime",
                "frequency": "once",
                "tolerance_pct": 0.0,
                "channels_json": '["browser"]',
                "targets_json": "{}",
                "note": "Golden breakout",
                "status": "active",
                "last_price": 300.0,
                "last_side": "below",
                "last_bar_time": 1700000000,
                "trigger_count": 0,
                "d_tool_type": "ntFibonacci",
                "d_label": "THYAO Fib",
                "d_points_json": '[{"timestamp":1700000000000,"value":350.0},{"timestamp":1700003600000,"value":250.0}]',
                "d_fib_levels_json": "[]",
            }
        else:
            self._last = None

    def fetchone(self):
        return self._last

    def fetchall(self):
        return [self._last] if self._last else []

    def close(self):
        pass


def test_evaluate_alert_triggers_browser_notification(monkeypatch):
    import app.services.chart_drawings as mod

    conn = _DummyConn()
    monkeypatch.setattr(mod, "_SCHEMA_READY", True)
    monkeypatch.setattr(mod, "get_db_connection", lambda: conn)
    monkeypatch.setattr(mod, "get_notification_settings", lambda uid: {})

    svc = ChartDrawingService()
    monkeypatch.setattr(
        svc.kline,
        "get_kline",
        lambda **kw: [
            {"time": 1700000000, "close": 300.0},
            {"time": 1700003600, "close": 310.0},
        ],
    )
    # 0.618 of [350, 250] is 250 + 100*0.618 = 311.8 -> breakout to 313.0 triggers!
    monkeypatch.setattr(svc.kline, "get_realtime_price", lambda **kw: {"price": 313.0})

    sent = []
    monkeypatch.setattr(
        svc.notifier,
        "_notify_browser",
        lambda **kw: (sent.append(kw) or True, ""),
    )

    out = svc.evaluate_alert(9)
    assert out["triggered"] is True
    assert out["status"] == "triggered"
    assert abs(out["target_low"] - 311.8) < 1e-6
    assert len(sent) == 1
    assert sent[0]["signal_type"] == "drawing_alert"
    assert "Fib 61.8%" in sent[0]["title"]
    assert conn.committed is True
