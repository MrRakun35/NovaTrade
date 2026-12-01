"""Persistent chart drawings, Fibonacci levels, and breakout alert service."""

from __future__ import annotations

import html
import json
import math
import os
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.services.kline import KlineService
from app.services.signal_notifier import SignalNotifier
from app.services.user_preferences import get_notification_settings
from app.utils.db import get_db_connection
from app.utils.logger import get_logger

logger = get_logger(__name__)

VALID_CONDITIONS = frozenset({"cross_above", "cross_below", "cross_any", "touch_or_enter"})
VALID_EVAL_MODES = frozenset({"realtime", "candle_close"})
VALID_FREQUENCIES = frozenset({"once", "every_bar"})
VALID_TARGET_KINDS = frozenset({"line", "fib_level", "zone_upper", "zone_lower", "zone_enter"})
VALID_ALERT_STATUSES = frozenset({"active", "paused", "triggered"})
VALID_CHANNELS = frozenset({"browser", "email", "telegram", "discord", "webhook"})

DEFAULT_FIB_LEVELS: list[dict[str, Any]] = [
    {"ratio": 0.0, "enabled": True, "color": "#787b86"},
    {"ratio": 0.236, "enabled": True, "color": "#f44336"},
    {"ratio": 0.382, "enabled": True, "color": "#ff9800"},
    {"ratio": 0.5, "enabled": True, "color": "#4caf50"},
    {"ratio": 0.618, "enabled": True, "color": "#2196f3"},
    {"ratio": 0.786, "enabled": True, "color": "#9c27b0"},
    {"ratio": 1.0, "enabled": True, "color": "#787b86"},
    {"ratio": 1.272, "enabled": False, "color": "#00bcd4"},
    {"ratio": 1.618, "enabled": False, "color": "#e91e63"},
]

_HORIZONTAL_TOOLS = frozenset({
    "horizontalStraightLine",
    "horizontalRayLine",
    "horizontalSegment",
    "priceLine",
    "horizontalLine",
    "horizontalRay",
})
_LINEAR_TOOLS = frozenset({"segment", "rayLine", "straightLine", "qdArrow", "line", "ray", "arrow"})
_FIB_TOOLS = frozenset({"ntFibonacci", "fibonacciLine"})
_CHANNEL_TOOLS = frozenset({"parallelStraightLine", "priceChannelLine"})
_RECT_TOOLS = frozenset({"qdRectangle", "rectangle"})

_SCHEMA_LOCK = threading.Lock()
_SCHEMA_READY = False


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _to_ms(ts_val: Any) -> Optional[float]:
    if ts_val is None or ts_val == "":
        return None
    try:
        num = float(ts_val)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num) or num <= 0:
        return None
    return num * 1000.0 if num < 1e12 else num


def _to_float(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _loads_json(raw: Any, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, type(default)) else default
    except Exception:
        return default


def _normalize_points(points: Any) -> list[dict[str, Any]]:
    if not isinstance(points, list):
        return []
    out: list[dict[str, Any]] = []
    for pt in points:
        if not isinstance(pt, dict):
            continue
        item: dict[str, Any] = {}
        ts = _to_ms(pt.get("timestamp"))
        if ts is not None:
            item["timestamp"] = int(round(ts))
        val = _to_float(pt.get("value"))
        if val is not None:
            item["value"] = val
        if pt.get("dataIndex") is not None:
            try:
                item["dataIndex"] = int(pt["dataIndex"])
            except (TypeError, ValueError):
                pass
        if item:
            out.append(item)
    return out


def _normalize_fib_levels(levels: Any) -> list[dict[str, Any]]:
    if not isinstance(levels, list) or not levels:
        return [dict(item) for item in DEFAULT_FIB_LEVELS]
    out: list[dict[str, Any]] = []
    seen: set[float] = set()
    for item in levels:
        if not isinstance(item, dict):
            continue
        ratio = _to_float(item.get("ratio"))
        if ratio is None:
            continue
        ratio = round(ratio, 6)
        if ratio in seen:
            continue
        seen.add(ratio)
        color = str(item.get("color") or "#2196f3").strip()[:32] or "#2196f3"
        enabled = bool(item.get("enabled", True))
        out.append({"ratio": ratio, "enabled": enabled, "color": color})
    return sorted(out, key=lambda x: x["ratio"])


def _normalize_channels(channels: Any) -> list[str]:
    if not isinstance(channels, list):
        return ["browser"]
    cleaned = [str(c).strip().lower() for c in channels if str(c).strip().lower() in VALID_CHANNELS]
    return list(dict.fromkeys(cleaned)) or ["browser"]


def _interp_line_y(
    p0: dict[str, Any],
    p1: dict[str, Any],
    eval_ts_ms: Optional[float],
    *,
    tool_type: str = "straightLine",
) -> Optional[float]:
    y0 = _to_float(p0.get("value"))
    y1 = _to_float(p1.get("value"))
    if y0 is None or y1 is None:
        return None
    t0 = _to_ms(p0.get("timestamp"))
    t1 = _to_ms(p1.get("timestamp"))
    if t0 is None or t1 is None or t0 == t1:
        return None
    t = float(eval_ts_ms) if eval_ts_ms is not None else t1
    if tool_type in ("segment", "line"):
        lo_t, hi_t = min(t0, t1), max(t0, t1)
        if t < lo_t or t > hi_t:
            return None
    elif tool_type in ("rayLine", "ray"):
        if t1 > t0 and t < t0:
            return None
        if t1 < t0 and t > t0:
            return None
    return y0 + (y1 - y0) * ((t - t0) / (t1 - t0))


def compute_target_levels(
    tool_type: str,
    points: Sequence[dict[str, Any]],
    *,
    target_kind: str = "line",
    fib_level: Optional[float] = None,
    eval_ts_ms: Optional[float] = None,
) -> Tuple[Optional[float], Optional[float]]:
    """Compute (low_level, high_level) for a drawing target at eval_ts_ms."""
    if not points:
        return None, None
    tool = str(tool_type or "").strip()

    if tool in _FIB_TOOLS or target_kind == "fib_level":
        if len(points) < 2 or fib_level is None:
            return None, None
        y0 = _to_float(points[0].get("value"))
        y1 = _to_float(points[1].get("value"))
        ratio = _to_float(fib_level)
        if y0 is None or y1 is None or ratio is None:
            return None, None
        # Matches klinecharts fibonacciLine formula: p1.value + (p0.value - p1.value) * ratio
        level_price = y1 + (y0 - y1) * ratio
        return level_price, level_price

    if tool in _HORIZONTAL_TOOLS:
        val = _to_float(points[0].get("value"))
        if val is None:
            return None, None
        if tool in ("horizontalSegment",):
            t0 = _to_ms(points[0].get("timestamp"))
            t1 = _to_ms(points[1].get("timestamp")) if len(points) > 1 else None
            if eval_ts_ms is not None and t0 is not None and t1 is not None:
                lo_t, hi_t = min(t0, t1), max(t0, t1)
                if eval_ts_ms < lo_t or eval_ts_ms > hi_t:
                    return None, None
        elif tool in ("horizontalRayLine", "horizontalRay"):
            t0 = _to_ms(points[0].get("timestamp"))
            t1 = _to_ms(points[1].get("timestamp")) if len(points) > 1 else None
            if eval_ts_ms is not None and t0 is not None and t1 is not None:
                if t1 >= t0 and eval_ts_ms < t0:
                    return None, None
                if t1 < t0 and eval_ts_ms > t0:
                    return None, None
        return val, val

    if tool in _LINEAR_TOOLS:
        if len(points) < 2:
            return None, None
        y = _interp_line_y(points[0], points[1], eval_ts_ms, tool_type=tool)
        return (y, y) if y is not None else (None, None)

    if tool in _RECT_TOOLS:
        if len(points) < 2:
            return None, None
        y0 = _to_float(points[0].get("value"))
        y1 = _to_float(points[1].get("value"))
        if y0 is None or y1 is None:
            return None, None
        lo, hi = min(y0, y1), max(y0, y1)
        if target_kind == "zone_upper":
            return hi, hi
        if target_kind == "zone_lower":
            return lo, lo
        return lo, hi

    if tool in _CHANNEL_TOOLS:
        if len(points) < 2:
            return None, None
        base_y = _interp_line_y(points[0], points[1], eval_ts_ms, tool_type="straightLine")
        if base_y is None:
            return None, None
        if len(points) < 3:
            return base_y, base_y
        t2 = _to_ms(points[2].get("timestamp"))
        y2 = _to_float(points[2].get("value"))
        if t2 is None or y2 is None:
            return base_y, base_y
        base_at_p2 = _interp_line_y(points[0], points[1], t2, tool_type="straightLine")
        if base_at_p2 is None:
            return base_y, base_y
        par_y = base_y + (y2 - base_at_p2)
        lo, hi = min(base_y, par_y), max(base_y, par_y)
        if target_kind == "zone_upper":
            return hi, hi
        if target_kind == "zone_lower":
            return lo, lo
        return lo, hi

    return None, None


def classify_side(
    price: float,
    low_level: float,
    high_level: float,
    tolerance_pct: float = 0.0,
) -> str:
    """Classify price relative to target band [low_level, high_level] with optional % tolerance."""
    tol = abs(high_level) * max(0.0, float(tolerance_pct or 0.0)) / 100.0
    is_band = (high_level > low_level) or (tol > 0.0)
    if is_band and (low_level - tol) <= price <= (high_level + tol):
        return "inside"
    if price > high_level + tol:
        return "above"
    if price < low_level - tol:
        return "below"
    return "inside" if is_band else "above"


def check_trigger(
    condition: str,
    prev_side: Optional[str],
    curr_side: str,
    prev_price: Optional[float],
    curr_price: float,
    low_level: float,
    high_level: float,
    tolerance_pct: float = 0.0,
) -> bool:
    """Determine whether a breakout/cross/touch alert condition triggered."""
    if prev_side is None:
        return False

    cond = str(condition or "cross_above").strip().lower()
    tol = abs(high_level) * max(0.0, float(tolerance_pct or 0.0)) / 100.0

    crossed_up = (prev_side == "below" and curr_side in ("above", "inside")) or (
        prev_price is not None and prev_price <= (high_level + tol) and curr_price > (high_level + tol)
    )
    crossed_down = (prev_side == "above" and curr_side in ("below", "inside")) or (
        prev_price is not None and prev_price >= (low_level - tol) and curr_price < (low_level - tol)
    )

    if cond == "cross_above":
        return crossed_up
    if cond == "cross_below":
        return crossed_down
    if cond == "cross_any":
        return crossed_up or crossed_down
    if cond == "touch_or_enter":
        if curr_side == "inside" and prev_side != "inside":
            return True
        return crossed_up or crossed_down
    return False


def ensure_chart_drawings_schema() -> None:
    """Create qd_chart_drawings and qd_chart_drawing_alerts tables idempotently."""
    global _SCHEMA_READY
    if _SCHEMA_READY:
        return
    with _SCHEMA_LOCK:
        if _SCHEMA_READY:
            return
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS qd_chart_drawings (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL DEFAULT 1,
                    client_id VARCHAR(128) DEFAULT '',
                    market VARCHAR(32) NOT NULL,
                    symbol VARCHAR(64) NOT NULL,
                    exchange_id VARCHAR(32) DEFAULT '',
                    market_type VARCHAR(16) DEFAULT 'spot',
                    timeframe VARCHAR(16) NOT NULL,
                    tool_type VARCHAR(64) NOT NULL,
                    label VARCHAR(120) DEFAULT '',
                    points_json TEXT NOT NULL DEFAULT '[]',
                    styles_json TEXT NOT NULL DEFAULT '{}',
                    fib_levels_json TEXT NOT NULL DEFAULT '[]',
                    locked SMALLINT NOT NULL DEFAULT 0,
                    visible SMALLINT NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
                """
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chart_drawings_scope "
                "ON qd_chart_drawings(user_id, market, symbol, timeframe)"
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS qd_chart_drawing_alerts (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL DEFAULT 1,
                    drawing_id INTEGER NOT NULL REFERENCES qd_chart_drawings(id) ON DELETE CASCADE,
                    market VARCHAR(32) NOT NULL,
                    symbol VARCHAR(64) NOT NULL,
                    exchange_id VARCHAR(32) DEFAULT '',
                    market_type VARCHAR(16) DEFAULT 'spot',
                    timeframe VARCHAR(16) NOT NULL,
                    target_kind VARCHAR(32) NOT NULL DEFAULT 'line',
                    fib_level DOUBLE PRECISION NULL,
                    condition VARCHAR(32) NOT NULL DEFAULT 'cross_above',
                    evaluation_mode VARCHAR(32) NOT NULL DEFAULT 'realtime',
                    frequency VARCHAR(32) NOT NULL DEFAULT 'once',
                    tolerance_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                    channels_json TEXT NOT NULL DEFAULT '["browser"]',
                    targets_json TEXT NOT NULL DEFAULT '{}',
                    note VARCHAR(500) DEFAULT '',
                    status VARCHAR(24) NOT NULL DEFAULT 'active',
                    last_price DOUBLE PRECISION NULL,
                    last_side VARCHAR(16) NULL,
                    last_bar_time BIGINT NULL,
                    last_triggered_at TIMESTAMP NULL,
                    trigger_count INTEGER NOT NULL DEFAULT 0,
                    next_check_at TIMESTAMP DEFAULT NOW(),
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
                """
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chart_drawing_alerts_user_drawing "
                "ON qd_chart_drawing_alerts(user_id, drawing_id)"
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chart_drawing_alerts_status_next "
                "ON qd_chart_drawing_alerts(status, next_check_at)"
            )
            db.commit()
            cur.close()
        _SCHEMA_READY = True


def _serialize_alert(row: Dict[str, Any]) -> Dict[str, Any]:
    last_trig = row.get("last_triggered_at")
    if hasattr(last_trig, "isoformat"):
        last_trig = last_trig.isoformat()
    created_at = row.get("created_at")
    if hasattr(created_at, "isoformat"):
        created_at = created_at.isoformat()
    updated_at = row.get("updated_at")
    if hasattr(updated_at, "isoformat"):
        updated_at = updated_at.isoformat()
    return {
        "id": int(row["id"]),
        "user_id": int(row["user_id"]),
        "drawing_id": int(row["drawing_id"]),
        "market": str(row.get("market") or ""),
        "symbol": str(row.get("symbol") or ""),
        "exchange_id": str(row.get("exchange_id") or ""),
        "market_type": str(row.get("market_type") or "spot"),
        "timeframe": str(row.get("timeframe") or ""),
        "target_kind": str(row.get("target_kind") or "line"),
        "fib_level": float(row["fib_level"]) if row.get("fib_level") is not None else None,
        "condition": str(row.get("condition") or "cross_above"),
        "evaluation_mode": str(row.get("evaluation_mode") or "realtime"),
        "frequency": str(row.get("frequency") or "once"),
        "tolerance_pct": float(row.get("tolerance_pct") or 0.0),
        "channels": _loads_json(row.get("channels_json"), ["browser"]),
        "targets": _loads_json(row.get("targets_json"), {}),
        "note": str(row.get("note") or ""),
        "status": str(row.get("status") or "active"),
        "last_price": float(row["last_price"]) if row.get("last_price") is not None else None,
        "last_side": row.get("last_side"),
        "last_bar_time": int(row["last_bar_time"]) if row.get("last_bar_time") is not None else None,
        "last_triggered_at": last_trig,
        "trigger_count": int(row.get("trigger_count") or 0),
        "created_at": created_at,
        "updated_at": updated_at,
    }


def _serialize_drawing(row: Dict[str, Any], alerts: Optional[list[dict[str, Any]]] = None) -> Dict[str, Any]:
    created_at = row.get("created_at")
    if hasattr(created_at, "isoformat"):
        created_at = created_at.isoformat()
    updated_at = row.get("updated_at")
    if hasattr(updated_at, "isoformat"):
        updated_at = updated_at.isoformat()
    return {
        "id": int(row["id"]),
        "user_id": int(row["user_id"]),
        "client_id": str(row.get("client_id") or ""),
        "market": str(row.get("market") or ""),
        "symbol": str(row.get("symbol") or ""),
        "exchange_id": str(row.get("exchange_id") or ""),
        "market_type": str(row.get("market_type") or "spot"),
        "timeframe": str(row.get("timeframe") or ""),
        "tool_type": str(row.get("tool_type") or ""),
        "label": str(row.get("label") or ""),
        "points": _loads_json(row.get("points_json"), []),
        "styles": _loads_json(row.get("styles_json"), {}),
        "fib_levels": _loads_json(row.get("fib_levels_json"), []),
        "locked": bool(row.get("locked")),
        "visible": bool(row.get("visible", 1)),
        "alerts": alerts if alerts is not None else [],
        "created_at": created_at,
        "updated_at": updated_at,
    }


class ChartDrawingService:
    """CRUD and background breakout evaluation for persistent chart drawings."""

    def __init__(self) -> None:
        self.kline = KlineService()
        self.notifier = SignalNotifier()

    def list_drawings(
        self,
        user_id: int,
        *,
        market: str,
        symbol: str,
        timeframe: str,
    ) -> list[dict[str, Any]]:
        ensure_chart_drawings_schema()
        mkt = str(market or "Crypto").strip()
        sym = str(symbol or "").strip()
        tf = str(timeframe or "1H").strip()
        if not sym:
            return []
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                """
                SELECT *
                FROM qd_chart_drawings
                WHERE user_id = ? AND market = ? AND symbol = ? AND timeframe = ?
                ORDER BY id ASC
                """,
                (int(user_id), mkt, sym, tf),
            )
            drawing_rows = [dict(r) for r in (cur.fetchall() or [])]
            if not drawing_rows:
                cur.close()
                return []
            ids = [int(r["id"]) for r in drawing_rows]
            placeholders = ",".join(["?"] * len(ids))
            cur.execute(
                f"""
                SELECT *
                FROM qd_chart_drawing_alerts
                WHERE user_id = ? AND drawing_id IN ({placeholders})
                ORDER BY id ASC
                """,
                (int(user_id), *ids),
            )
            alert_rows = [dict(r) for r in (cur.fetchall() or [])]
            cur.close()

        alerts_by_drawing: dict[int, list[dict[str, Any]]] = {}
        for row in alert_rows:
            did = int(row["drawing_id"])
            alerts_by_drawing.setdefault(did, []).append(_serialize_alert(row))

        return [_serialize_drawing(r, alerts_by_drawing.get(int(r["id"]), [])) for r in drawing_rows]

    def upsert_drawing(self, user_id: int, payload: Dict[str, Any]) -> dict[str, Any]:
        ensure_chart_drawings_schema()
        market = str(payload.get("market") or "").strip()
        symbol = str(payload.get("symbol") or "").strip()
        timeframe = str(payload.get("timeframe") or "").strip()
        tool_type = str(payload.get("tool_type") or "").strip()
        if not market or not symbol or not timeframe or not tool_type:
            raise ValueError("market, symbol, timeframe, and tool_type are required")

        drawing_id = payload.get("id")
        client_id = str(payload.get("client_id") or "").strip()[:128]
        exchange_id = str(payload.get("exchange_id") or "").strip()[:32]
        market_type = str(payload.get("market_type") or "spot").strip()[:16] or "spot"
        label = str(payload.get("label") or "").strip()[:120]
        points = _normalize_points(payload.get("points"))
        styles = payload.get("styles") if isinstance(payload.get("styles"), dict) else {}
        fib_levels = (
            _normalize_fib_levels(payload.get("fib_levels"))
            if (tool_type in _FIB_TOOLS or payload.get("fib_levels"))
            else []
        )
        locked = 1 if payload.get("locked") else 0
        visible = 0 if payload.get("visible") is False else 1

        with get_db_connection() as db:
            cur = db.cursor()
            existing = None
            if drawing_id:
                cur.execute(
                    "SELECT * FROM qd_chart_drawings WHERE id = ? AND user_id = ?",
                    (int(drawing_id), int(user_id)),
                )
                existing = cur.fetchone()
            elif client_id:
                cur.execute(
                    """
                    SELECT * FROM qd_chart_drawings
                    WHERE user_id = ? AND client_id = ? AND market = ? AND symbol = ? AND timeframe = ?
                    """,
                    (int(user_id), client_id, market, symbol, timeframe),
                )
                existing = cur.fetchone()

            if existing:
                did = int(existing["id"])
                cur.execute(
                    """
                    UPDATE qd_chart_drawings
                    SET label = ?, points_json = ?, styles_json = ?, fib_levels_json = ?,
                        locked = ?, visible = ?, updated_at = NOW()
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        label,
                        json.dumps(points, ensure_ascii=False),
                        json.dumps(styles, ensure_ascii=False),
                        json.dumps(fib_levels, ensure_ascii=False),
                        locked,
                        visible,
                        did,
                        int(user_id),
                    ),
                )
                if points != _loads_json(existing.get("points_json"), []):
                    cur.execute(
                        "UPDATE qd_chart_drawing_alerts SET last_side = NULL, updated_at = NOW() "
                        "WHERE drawing_id = ? AND user_id = ? AND status = 'active'",
                        (did, int(user_id)),
                    )
            else:
                cur.execute(
                    """
                    INSERT INTO qd_chart_drawings
                    (user_id, client_id, market, symbol, exchange_id, market_type, timeframe,
                     tool_type, label, points_json, styles_json, fib_levels_json, locked, visible)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    RETURNING id
                    """,
                    (
                        int(user_id),
                        client_id,
                        market,
                        symbol,
                        exchange_id,
                        market_type,
                        timeframe,
                        tool_type,
                        label,
                        json.dumps(points, ensure_ascii=False),
                        json.dumps(styles, ensure_ascii=False),
                        json.dumps(fib_levels, ensure_ascii=False),
                        locked,
                        visible,
                    ),
                )
                inserted = cur.fetchone()
                did = int(inserted["id"])

            db.commit()
            cur.execute("SELECT * FROM qd_chart_drawings WHERE id = ? AND user_id = ?", (did, int(user_id)))
            row = dict(cur.fetchone())
            cur.execute(
                "SELECT * FROM qd_chart_drawing_alerts WHERE drawing_id = ? AND user_id = ? ORDER BY id ASC",
                (did, int(user_id)),
            )
            alerts = [_serialize_alert(dict(a)) for a in (cur.fetchall() or [])]
            cur.close()
        return _serialize_drawing(row, alerts)

    def update_drawing(self, user_id: int, drawing_id: int, payload: Dict[str, Any]) -> dict[str, Any]:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT * FROM qd_chart_drawings WHERE id = ? AND user_id = ?",
                (int(drawing_id), int(user_id)),
            )
            existing = cur.fetchone()
            if not existing:
                cur.close()
                raise ValueError("Drawing not found")
            existing = dict(existing)

            label = str(payload.get("label", existing.get("label") or "")).strip()[:120]
            old_points = _loads_json(existing.get("points_json"), [])
            points = _normalize_points(payload["points"]) if "points" in payload else old_points
            styles = payload["styles"] if isinstance(payload.get("styles"), dict) else _loads_json(existing.get("styles_json"), {})
            fib_levels = (
                _normalize_fib_levels(payload["fib_levels"])
                if "fib_levels" in payload
                else _loads_json(existing.get("fib_levels_json"), [])
            )
            locked = (1 if payload["locked"] else 0) if "locked" in payload else int(existing.get("locked") or 0)
            visible = (1 if payload["visible"] else 0) if "visible" in payload else int(existing.get("visible", 1))

            cur.execute(
                """
                UPDATE qd_chart_drawings
                SET label = ?, points_json = ?, styles_json = ?, fib_levels_json = ?,
                    locked = ?, visible = ?, updated_at = NOW()
                WHERE id = ? AND user_id = ?
                """,
                (
                    label,
                    json.dumps(points, ensure_ascii=False),
                    json.dumps(styles, ensure_ascii=False),
                    json.dumps(fib_levels, ensure_ascii=False),
                    locked,
                    visible,
                    int(drawing_id),
                    int(user_id),
                ),
            )
            if points != old_points:
                cur.execute(
                    "UPDATE qd_chart_drawing_alerts SET last_side = NULL, updated_at = NOW() "
                    "WHERE drawing_id = ? AND user_id = ? AND status = 'active'",
                    (int(drawing_id), int(user_id)),
                )
            db.commit()
            cur.execute("SELECT * FROM qd_chart_drawings WHERE id = ?", (int(drawing_id),))
            row = dict(cur.fetchone())
            cur.execute(
                "SELECT * FROM qd_chart_drawing_alerts WHERE drawing_id = ? AND user_id = ? ORDER BY id ASC",
                (int(drawing_id), int(user_id)),
            )
            alerts = [_serialize_alert(dict(a)) for a in (cur.fetchall() or [])]
            cur.close()
        return _serialize_drawing(row, alerts)

    def delete_drawing(self, user_id: int, drawing_id: int) -> bool:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "DELETE FROM qd_chart_drawings WHERE id = ? AND user_id = ?",
                (int(drawing_id), int(user_id)),
            )
            deleted = cur.rowcount > 0
            db.commit()
            cur.close()
        return deleted

    def clear_drawings(
        self,
        user_id: int,
        *,
        market: str,
        symbol: str,
        timeframe: str,
    ) -> int:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                """
                DELETE FROM qd_chart_drawings
                WHERE user_id = ? AND market = ? AND symbol = ? AND timeframe = ?
                """,
                (int(user_id), str(market or "").strip(), str(symbol or "").strip(), str(timeframe or "").strip()),
            )
            count = int(cur.rowcount or 0)
            db.commit()
            cur.close()
        return count

    def list_alerts(
        self,
        user_id: int,
        *,
        market: Optional[str] = None,
        symbol: Optional[str] = None,
        drawing_id: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        ensure_chart_drawings_schema()
        where = ["a.user_id = ?"]
        args: list[Any] = [int(user_id)]
        if market:
            where.append("a.market = ?")
            args.append(str(market).strip())
        if symbol:
            where.append("a.symbol = ?")
            args.append(str(symbol).strip())
        if drawing_id:
            where.append("a.drawing_id = ?")
            args.append(int(drawing_id))
        where_sql = " AND ".join(where)
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                f"""
                SELECT a.*, d.tool_type AS drawing_tool_type, d.label AS drawing_label, d.points_json AS drawing_points_json
                FROM qd_chart_drawing_alerts a
                JOIN qd_chart_drawings d ON d.id = a.drawing_id
                WHERE {where_sql}
                ORDER BY a.id DESC
                """,
                tuple(args),
            )
            rows = [dict(r) for r in (cur.fetchall() or [])]
            cur.close()
        out: list[dict[str, Any]] = []
        for row in rows:
            item = _serialize_alert(row)
            item["tool_type"] = str(row.get("drawing_tool_type") or "")
            item["drawing_label"] = str(row.get("drawing_label") or "")
            pts = _loads_json(row.get("drawing_points_json"), [])
            lo, hi = compute_target_levels(
                item["tool_type"],
                pts,
                target_kind=item["target_kind"],
                fib_level=item["fib_level"],
            )
            item["target_low"] = round(lo, 6) if lo is not None else None
            item["target_high"] = round(hi, 6) if hi is not None else None
            out.append(item)
        return out

    def create_alerts(self, user_id: int, payload: Dict[str, Any]) -> list[dict[str, Any]]:
        ensure_chart_drawings_schema()
        try:
            drawing_id = int(payload.get("drawing_id") or 0)
        except (TypeError, ValueError):
            drawing_id = 0
        if drawing_id <= 0:
            raise ValueError("drawing_id is required")

        condition = str(payload.get("condition") or "cross_above").strip().lower()
        if condition not in VALID_CONDITIONS:
            raise ValueError(f"Unsupported condition: {condition}")
        eval_mode = str(payload.get("evaluation_mode") or "realtime").strip().lower()
        if eval_mode not in VALID_EVAL_MODES:
            raise ValueError(f"Unsupported evaluation_mode: {eval_mode}")
        frequency = str(payload.get("frequency") or "once").strip().lower()
        if frequency not in VALID_FREQUENCIES:
            raise ValueError(f"Unsupported frequency: {frequency}")

        tolerance_pct = max(0.0, min(10.0, float(payload.get("tolerance_pct") or 0.0)))
        channels = _normalize_channels(payload.get("channels"))
        targets = payload.get("targets") if isinstance(payload.get("targets"), dict) else {}
        note = str(payload.get("note") or "").strip()[:500]
        target_kind = str(payload.get("target_kind") or "line").strip().lower()
        if target_kind not in VALID_TARGET_KINDS:
            raise ValueError(f"Unsupported target_kind: {target_kind}")

        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT * FROM qd_chart_drawings WHERE id = ? AND user_id = ?",
                (drawing_id, int(user_id)),
            )
            drawing = cur.fetchone()
            if not drawing:
                cur.close()
                raise ValueError("Drawing not found")
            drawing = dict(drawing)

            fib_list: list[Optional[float]] = []
            if isinstance(payload.get("fib_levels"), list) and payload["fib_levels"]:
                for lv in payload["fib_levels"]:
                    num = _to_float(lv)
                    if num is not None:
                        fib_list.append(round(num, 6))
                target_kind = "fib_level"
            elif target_kind == "fib_level" or payload.get("fib_level") is not None:
                num = _to_float(payload.get("fib_level"))
                if num is None:
                    cur.close()
                    raise ValueError("fib_level is required for Fibonacci alerts")
                fib_list.append(round(num, 6))
                target_kind = "fib_level"
            else:
                fib_list.append(None)

            created_ids: list[int] = []
            for fib_ratio in fib_list:
                cur.execute(
                    """
                    INSERT INTO qd_chart_drawing_alerts
                    (user_id, drawing_id, market, symbol, exchange_id, market_type, timeframe,
                     target_kind, fib_level, condition, evaluation_mode, frequency, tolerance_pct,
                     channels_json, targets_json, note, status, next_check_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', NOW())
                    RETURNING id
                    """,
                    (
                        int(user_id),
                        drawing_id,
                        str(drawing["market"]),
                        str(drawing["symbol"]),
                        str(drawing.get("exchange_id") or ""),
                        str(drawing.get("market_type") or "spot"),
                        str(drawing["timeframe"]),
                        target_kind,
                        fib_ratio,
                        condition,
                        eval_mode,
                        frequency,
                        tolerance_pct,
                        json.dumps(channels, ensure_ascii=False),
                        json.dumps(targets, ensure_ascii=False),
                        note,
                    ),
                )
                created_ids.append(int(cur.fetchone()["id"]))

            db.commit()
            placeholders = ",".join(["?"] * len(created_ids))
            cur.execute(
                f"SELECT * FROM qd_chart_drawing_alerts WHERE id IN ({placeholders}) ORDER BY id ASC",
                tuple(created_ids),
            )
            rows = [_serialize_alert(dict(r)) for r in (cur.fetchall() or [])]
            cur.close()
        return rows

    def update_alert(self, user_id: int, alert_id: int, payload: Dict[str, Any]) -> dict[str, Any]:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT * FROM qd_chart_drawing_alerts WHERE id = ? AND user_id = ?",
                (int(alert_id), int(user_id)),
            )
            existing = cur.fetchone()
            if not existing:
                cur.close()
                raise ValueError("Alert not found")
            existing = dict(existing)

            condition = str(payload.get("condition", existing.get("condition") or "cross_above")).strip().lower()
            if condition not in VALID_CONDITIONS:
                cur.close()
                raise ValueError(f"Unsupported condition: {condition}")
            eval_mode = str(payload.get("evaluation_mode", existing.get("evaluation_mode") or "realtime")).strip().lower()
            if eval_mode not in VALID_EVAL_MODES:
                cur.close()
                raise ValueError(f"Unsupported evaluation_mode: {eval_mode}")
            frequency = str(payload.get("frequency", existing.get("frequency") or "once")).strip().lower()
            if frequency not in VALID_FREQUENCIES:
                cur.close()
                raise ValueError(f"Unsupported frequency: {frequency}")
            status = str(payload.get("status", existing.get("status") or "active")).strip().lower()
            if status not in VALID_ALERT_STATUSES:
                cur.close()
                raise ValueError(f"Unsupported status: {status}")

            target_kind = str(payload.get("target_kind", existing.get("target_kind") or "line")).strip().lower()
            if target_kind not in VALID_TARGET_KINDS:
                cur.close()
                raise ValueError(f"Unsupported target_kind: {target_kind}")
            fib_level = (
                _to_float(payload["fib_level"])
                if "fib_level" in payload
                else existing.get("fib_level")
            )
            tolerance_pct = max(
                0.0,
                min(10.0, float(payload.get("tolerance_pct", existing.get("tolerance_pct") or 0.0))),
            )
            channels = (
                _normalize_channels(payload["channels"])
                if "channels" in payload
                else _loads_json(existing.get("channels_json"), ["browser"])
            )
            targets = (
                payload["targets"]
                if isinstance(payload.get("targets"), dict)
                else _loads_json(existing.get("targets_json"), {})
            )
            note = str(payload.get("note", existing.get("note") or "")).strip()[:500]
            reset_side = (status == "active" and existing.get("status") != "active") or (
                fib_level != existing.get("fib_level") or target_kind != existing.get("target_kind")
            )
            cur.execute(
                """
                UPDATE qd_chart_drawing_alerts
                SET target_kind = ?, fib_level = ?, condition = ?, evaluation_mode = ?,
                    frequency = ?, tolerance_pct = ?, channels_json = ?, targets_json = ?,
                    note = ?, status = ?, last_side = CASE WHEN ? THEN NULL ELSE last_side END,
                    next_check_at = NOW(), updated_at = NOW()
                WHERE id = ? AND user_id = ?
                """,
                (
                    target_kind,
                    fib_level,
                    condition,
                    eval_mode,
                    frequency,
                    tolerance_pct,
                    json.dumps(channels, ensure_ascii=False),
                    json.dumps(targets, ensure_ascii=False),
                    note,
                    status,
                    bool(reset_side),
                    int(alert_id),
                    int(user_id),
                ),
            )
            db.commit()
            cur.execute("SELECT * FROM qd_chart_drawing_alerts WHERE id = ?", (int(alert_id),))
            row = _serialize_alert(dict(cur.fetchone()))
            cur.close()
        return row

    def delete_alert(self, user_id: int, alert_id: int) -> bool:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "DELETE FROM qd_chart_drawing_alerts WHERE id = ? AND user_id = ?",
                (int(alert_id), int(user_id)),
            )
            deleted = cur.rowcount > 0
            db.commit()
            cur.close()
        return deleted

    def _fetch_market_prices(self, alert: Dict[str, Any]) -> Tuple[Optional[float], Optional[float], Optional[int]]:
        """Return (curr_price, prev_price, eval_bar_time_sec) for an alert."""
        market = str(alert["market"])
        symbol = str(alert["symbol"])
        timeframe = str(alert["timeframe"])
        exchange_id = str(alert.get("exchange_id") or "").strip() or None
        market_type = str(alert.get("market_type") or "").strip() or None
        eval_mode = str(alert.get("evaluation_mode") or "realtime").lower()

        bars = self.kline.get_kline(
            market=market,
            symbol=symbol,
            timeframe=timeframe,
            limit=4,
            exchange_id=exchange_id,
            market_type=market_type,
        ) or []

        if eval_mode == "candle_close":
            if len(bars) < 3:
                return None, None, None
            closed_bar = bars[-2]
            prev_bar = bars[-3]
            curr_price = _to_float(closed_bar.get("close"))
            prev_price = _to_float(prev_bar.get("close"))
            bar_time = int(closed_bar.get("time") or 0)
            return curr_price, prev_price, (bar_time or None)

        # Realtime mode: try live ticker price first, fall back to latest bar close
        curr_price = None
        bar_time = int(bars[-1]["time"]) if bars else None
        try:
            rt = self.kline.get_realtime_price(
                market=market,
                symbol=symbol,
                force_refresh=True,
                exchange_id=exchange_id,
                market_type=market_type,
            )
            p = _to_float((rt or {}).get("price"))
            if p is not None and p > 0:
                curr_price = p
        except Exception:
            curr_price = None

        if curr_price is None and bars:
            curr_price = _to_float(bars[-1].get("close"))

        prev_price = _to_float(bars[-2].get("close")) if len(bars) >= 2 else _to_float(alert.get("last_price"))
        return curr_price, prev_price, bar_time

    def _build_notification(
        self,
        alert: Dict[str, Any],
        drawing: Dict[str, Any],
        *,
        curr_price: float,
        low_level: Optional[float],
        high_level: Optional[float],
        is_test: bool = False,
    ) -> Tuple[str, str, str, str, dict[str, Any]]:
        symbol = str(alert["symbol"])
        market = str(alert["market"])
        timeframe = str(alert["timeframe"])
        condition = str(alert["condition"])
        label = str(drawing.get("label") or "").strip() or str(drawing.get("tool_type") or "Drawing")
        fib_level = alert.get("fib_level")

        target_desc = label
        if fib_level is not None:
            target_desc = f"{label} (Fib {float(fib_level) * 100:.1f}%)"
        elif alert.get("target_kind") == "zone_upper":
            target_desc = f"{label} (Üst Bant)"
        elif alert.get("target_kind") == "zone_lower":
            target_desc = f"{label} (Alt Bant)"
        elif alert.get("target_kind") == "zone_enter":
            target_desc = f"{label} (Bölge)"

        cond_labels = {
            "cross_above": "Yukarı Kırılım",
            "cross_below": "Aşağı Kırılım",
            "cross_any": "Kırılım",
            "touch_or_enter": "Temas / Bölge Girişi",
        }
        cond_text = cond_labels.get(condition, condition)

        if low_level is not None and high_level is not None:
            level_text = (
                f"{low_level:.4g}"
                if abs(high_level - low_level) < 1e-9
                else f"{low_level:.4g} - {high_level:.4g}"
            )
        else:
            level_text = "--"

        prefix = "[TEST] " if is_test else ""
        title = f"{prefix}{symbol} ({timeframe}) · {target_desc} — {cond_text}"
        note = str(alert.get("note") or "").strip()
        message = f"Fiyat: {curr_price:.4g} | Hedef: {level_text}"
        if note:
            message = f"{message} | Not: {note}"

        payload = {
            "source": "chart_drawing_alerts",
            "is_test": is_test,
            "drawing_id": int(drawing["id"]),
            "alert_id": int(alert["id"]),
            "market": market,
            "symbol": symbol,
            "timeframe": timeframe,
            "target_desc": target_desc,
            "condition": condition,
            "price": curr_price,
            "target_low": low_level,
            "target_high": high_level,
            "note": note,
        }
        email_html = (
            f"<div style='font-family:Inter,Arial,sans-serif;background:#0f1115;padding:24px;color:#e5e7eb;'>"
            f"<div style='max-width:560px;margin:0 auto;background:#181b20;border:1px solid #2b3139;border-radius:10px;padding:20px;'>"
            f"<div style='font-size:12px;color:#52c41a;font-weight:700;'>NovaTrade Grafik Alarmı</div>"
            f"<h3 style='margin:8px 0;color:#fff;'>{html.escape(title)}</h3>"
            f"<p style='color:#d1d5db;font-size:14px;'>{html.escape(message)}</p>"
            f"</div></div>"
        )
        telegram_html = (
            f"<b>{html.escape(title)}</b>\n"
            f"Fiyat: <code>{curr_price:.4g}</code> · Hedef: <code>{html.escape(level_text)}</code>"
            + (f"\nNot: {html.escape(note)}" if note else "")
        )
        return title, message, email_html, telegram_html, payload

    def _deliver(self, alert: Dict[str, Any], drawing: Dict[str, Any], **kwargs: Any) -> Dict[str, Any]:
        channels = _normalize_channels(_loads_json(alert.get("channels_json"), ["browser"]))
        raw_targets = _loads_json(alert.get("targets_json"), {})
        user_id = int(alert["user_id"])

        # Fall back to saved user notification preferences for empty channel targets
        saved = get_notification_settings(user_id) or {}
        targets = {
            "telegram": str(raw_targets.get("telegram_chat_id") or raw_targets.get("telegram") or saved.get("telegram_chat_id") or "").strip(),
            "telegram_bot_token": str(raw_targets.get("telegram_bot_token") or saved.get("telegram_bot_token") or "").strip(),
            "email": str(raw_targets.get("email") or saved.get("email") or "").strip(),
            "discord": str(raw_targets.get("discord_webhook") or raw_targets.get("discord") or saved.get("discord_webhook") or "").strip(),
            "webhook": str(raw_targets.get("webhook_url") or raw_targets.get("webhook") or saved.get("webhook_url") or "").strip(),
            "webhook_token": str(raw_targets.get("webhook_token") or saved.get("webhook_token") or "").strip(),
            "webhook_signing_secret": str(raw_targets.get("webhook_signing_secret") or saved.get("webhook_signing_secret") or "").strip(),
        }

        title, message, email_html, telegram_html, payload = self._build_notification(alert, drawing, **kwargs)
        result: Dict[str, Any] = {}

        if "browser" in channels:
            ok, msg = self.notifier._notify_browser(
                strategy_id=None,
                symbol=str(alert["symbol"]),
                signal_type="drawing_alert",
                channels=channels,
                title=title,
                message=message,
                payload=payload,
                user_id=user_id,
            )
            result["browser"] = {"ok": ok, "message": msg}
        if "telegram" in channels:
            ok, msg = self.notifier._notify_telegram(
                chat_id=targets["telegram"],
                text=telegram_html,
                token_override=targets["telegram_bot_token"],
                parse_mode="HTML",
            )
            result["telegram"] = {"ok": ok, "message": msg}
        if "discord" in channels:
            ok, msg = self.notifier._notify_discord(
                url=targets["discord"],
                payload=payload,
                fallback_text=f"{title}\n{message}",
            )
            result["discord"] = {"ok": ok, "message": msg}
        if "email" in channels:
            ok, msg = self.notifier._notify_email(
                to_email=targets["email"],
                subject=title,
                body_text=message,
                body_html=email_html,
            )
            result["email"] = {"ok": ok, "message": msg}
        if "webhook" in channels:
            ok, msg = self.notifier._notify_webhook(
                url=targets["webhook"],
                payload=payload,
                token_override=targets["webhook_token"],
                signing_secret_override=targets["webhook_signing_secret"],
            )
            result["webhook"] = {"ok": ok, "message": msg}

        return result

    def evaluate_alert(self, alert_id: int, *, force_notify: bool = False) -> Dict[str, Any]:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                """
                SELECT a.*, d.tool_type AS d_tool_type, d.label AS d_label,
                       d.points_json AS d_points_json, d.fib_levels_json AS d_fib_levels_json
                FROM qd_chart_drawing_alerts a
                JOIN qd_chart_drawings d ON d.id = a.drawing_id
                WHERE a.id = ?
                """,
                (int(alert_id),),
            )
            row = cur.fetchone()
            cur.close()
        if not row:
            raise ValueError("Alert not found")
        row = dict(row)
        drawing = {
            "id": row["drawing_id"],
            "tool_type": row["d_tool_type"],
            "label": row["d_label"],
            "points": _loads_json(row.get("d_points_json"), []),
        }

        curr_price, prev_price, bar_time = self._fetch_market_prices(row)
        eval_ts_ms = _to_ms(bar_time) if bar_time else None
        lo, hi = compute_target_levels(
            drawing["tool_type"],
            drawing["points"],
            target_kind=str(row.get("target_kind") or "line"),
            fib_level=_to_float(row.get("fib_level")),
            eval_ts_ms=eval_ts_ms,
        )

        triggered = False
        delivery: Dict[str, Any] = {}
        new_side = row.get("last_side")
        new_status = str(row.get("status") or "active")
        eval_mode = str(row.get("evaluation_mode") or "realtime").lower()
        check_interval = 15 if eval_mode == "realtime" else 45
        next_check = _now_utc() + timedelta(seconds=check_interval)

        if force_notify:
            test_price = curr_price if curr_price is not None else (hi or lo or 0.0)
            delivery = self._deliver(
                row,
                drawing,
                curr_price=test_price,
                low_level=lo,
                high_level=hi,
                is_test=True,
            )
            return {
                "alert_id": int(alert_id),
                "triggered": True,
                "is_test": True,
                "current_price": curr_price,
                "target_low": lo,
                "target_high": hi,
                "delivery": delivery,
            }

        if curr_price is not None and lo is not None and hi is not None:
            tol = float(row.get("tolerance_pct") or 0.0)
            curr_side = classify_side(curr_price, lo, hi, tol)
            prev_side = row.get("last_side")
            if eval_mode == "candle_close" and row.get("last_bar_time") == bar_time and bar_time is not None:
                # Already evaluated this closed candle
                prev_side = None
            elif prev_side is None and prev_price is not None and eval_mode == "candle_close":
                prev_side = classify_side(prev_price, lo, hi, tol)

            triggered = check_trigger(
                str(row.get("condition") or "cross_above"),
                prev_side,
                curr_side,
                _to_float(row.get("last_price")) if eval_mode == "realtime" else prev_price,
                curr_price,
                lo,
                hi,
                tol,
            )
            new_side = curr_side
            if triggered:
                delivery = self._deliver(
                    row,
                    drawing,
                    curr_price=curr_price,
                    low_level=lo,
                    high_level=hi,
                    is_test=False,
                )
                if str(row.get("frequency") or "once").lower() == "once":
                    new_status = "triggered"

        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                """
                UPDATE qd_chart_drawing_alerts
                SET status = ?,
                    last_price = COALESCE(?, last_price),
                    last_side = ?,
                    last_bar_time = COALESCE(?, last_bar_time),
                    last_triggered_at = CASE WHEN ? THEN NOW() ELSE last_triggered_at END,
                    trigger_count = trigger_count + CASE WHEN ? THEN 1 ELSE 0 END,
                    next_check_at = ?,
                    updated_at = NOW()
                WHERE id = ?
                """,
                (
                    new_status,
                    curr_price,
                    new_side,
                    bar_time,
                    bool(triggered),
                    bool(triggered),
                    next_check,
                    int(alert_id),
                ),
            )
            db.commit()
            cur.close()

        return {
            "alert_id": int(alert_id),
            "triggered": triggered,
            "status": new_status,
            "current_price": curr_price,
            "target_low": lo,
            "target_high": hi,
            "last_side": new_side,
            "delivery": delivery,
        }

    def run_due_alerts(self, limit: int = 50) -> int:
        ensure_chart_drawings_schema()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                """
                SELECT id
                FROM qd_chart_drawing_alerts
                WHERE status = 'active' AND (next_check_at IS NULL OR next_check_at <= NOW())
                ORDER BY next_check_at ASC NULLS FIRST, id ASC
                LIMIT ?
                """,
                (max(1, min(int(limit), 200)),),
            )
            rows = cur.fetchall() or []
            cur.close()
        processed = 0
        for r in rows:
            try:
                self.evaluate_alert(int(r["id"]))
                processed += 1
            except Exception as exc:
                logger.warning("Chart drawing alert %s evaluation failed: %s", r.get("id"), exc)
        return processed


class ChartDrawingAlertWorker:
    """Background daemon polling due chart drawing breakout/level alerts."""

    def __init__(self) -> None:
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._service = ChartDrawingService()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="ChartDrawingAlertWorker", daemon=True)
        self._thread.start()
        logger.info("Chart drawing alert worker started")

    def is_alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self._service.run_due_alerts(limit=50)
            except Exception as exc:
                logger.warning("Chart drawing alert worker loop failed: %s", exc)
            interval = float(os.getenv("CHART_DRAWING_ALERT_WORKER_INTERVAL", "15"))
            self._stop.wait(max(5.0, interval))


_worker: Optional[ChartDrawingAlertWorker] = None


def get_chart_drawing_alert_worker() -> ChartDrawingAlertWorker:
    global _worker
    if _worker is None:
        _worker = ChartDrawingAlertWorker()
    return _worker


def start_chart_drawing_alert_worker() -> None:
    if os.getenv("ENABLE_CHART_DRAWING_ALERT_WORKER", "true").lower() not in ("1", "true", "yes", "on"):
        logger.info("Chart drawing alert worker disabled")
        return
    ensure_chart_drawings_schema()
    get_chart_drawing_alert_worker().start()
