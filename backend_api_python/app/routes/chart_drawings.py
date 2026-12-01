"""Persistent chart drawings, Fibonacci levels, and breakout alert routes."""

from __future__ import annotations

from flask import g, jsonify, request

from app.openapi.blueprint import HumanBlueprint as Blueprint
from app.services.chart_drawings import ChartDrawingService
from app.utils.auth import login_required
from app.utils.logger import get_logger
from app.utils.structured_redaction import redact_structured_secrets

logger = get_logger(__name__)
chart_drawings_blp = Blueprint("chart_drawings", __name__)
service = ChartDrawingService()


def _ok(data=None, msg: str = "success"):
    return jsonify({"code": 1, "msg": msg, "data": data})


def _fail(msg: str, status: int = 400):
    return jsonify({"code": 0, "msg": msg, "data": None}), status


def _user_id() -> int:
    direct = getattr(g, "user_id", None)
    if direct:
        return int(direct)
    user = getattr(g, "user", None)
    if isinstance(user, dict):
        return int(user.get("id") or 1)
    return 1


@chart_drawings_blp.route("/drawings", methods=["GET"])
@login_required
def list_drawings():
    """List saved chart drawings (with nested alerts) for the current symbol/timeframe."""
    try:
        market = request.args.get("market", "Crypto")
        symbol = request.args.get("symbol", "")
        timeframe = request.args.get("timeframe", "1H")
        items = service.list_drawings(
            _user_id(),
            market=market,
            symbol=symbol,
            timeframe=timeframe,
        )
        return _ok({"items": redact_structured_secrets(items)})
    except Exception as exc:
        logger.warning("list_drawings failed: %s", exc)
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawings", methods=["POST"])
@login_required
def upsert_drawing():
    """Create or update a persisted chart drawing."""
    try:
        payload = request.get_json(silent=True) or {}
        saved = service.upsert_drawing(_user_id(), payload)
        return _ok(redact_structured_secrets(saved))
    except ValueError as exc:
        return _fail(str(exc), 400)
    except Exception as exc:
        logger.exception("upsert_drawing failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawings/<int:drawing_id>", methods=["PUT"])
@login_required
def update_drawing(drawing_id: int):
    """Update points, styles, label, or Fibonacci levels on an existing drawing."""
    try:
        payload = request.get_json(silent=True) or {}
        updated = service.update_drawing(_user_id(), drawing_id, payload)
        return _ok(redact_structured_secrets(updated))
    except ValueError as exc:
        return _fail(str(exc), 404 if "not found" in str(exc).lower() else 400)
    except Exception as exc:
        logger.exception("update_drawing failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawings/<int:drawing_id>", methods=["DELETE"])
@login_required
def delete_drawing(drawing_id: int):
    """Delete a persisted drawing and all of its attached alerts."""
    try:
        deleted = service.delete_drawing(_user_id(), drawing_id)
        if not deleted:
            return _fail("Drawing not found", 404)
        return _ok(True)
    except Exception as exc:
        logger.exception("delete_drawing failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawings/clear", methods=["DELETE"])
@login_required
def clear_drawings():
    """Delete all drawings for the given (market, symbol, timeframe) chart scope."""
    try:
        market = request.args.get("market", "")
        symbol = request.args.get("symbol", "")
        timeframe = request.args.get("timeframe", "")
        if not symbol:
            return _fail("symbol is required", 400)
        count = service.clear_drawings(
            _user_id(),
            market=market,
            symbol=symbol,
            timeframe=timeframe,
        )
        return _ok({"deleted": count})
    except Exception as exc:
        logger.exception("clear_drawings failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawing-alerts", methods=["GET"])
@login_required
def list_drawing_alerts():
    """List breakout/level alerts attached to chart drawings."""
    try:
        market = request.args.get("market") or None
        symbol = request.args.get("symbol") or None
        drawing_id = request.args.get("drawing_id", type=int)
        items = service.list_alerts(
            _user_id(),
            market=market,
            symbol=symbol,
            drawing_id=drawing_id,
        )
        return _ok({"items": redact_structured_secrets(items)})
    except Exception as exc:
        logger.warning("list_drawing_alerts failed: %s", exc)
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawing-alerts", methods=["POST"])
@login_required
def create_drawing_alert():
    """Create one or more alerts (including batch Fibonacci level alerts) on a drawing."""
    try:
        payload = request.get_json(silent=True) or {}
        created = service.create_alerts(_user_id(), payload)
        return _ok({"items": redact_structured_secrets(created)})
    except ValueError as exc:
        return _fail(str(exc), 400)
    except Exception as exc:
        logger.exception("create_drawing_alert failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawing-alerts/<int:alert_id>", methods=["PUT"])
@login_required
def update_drawing_alert(alert_id: int):
    """Update, pause, or resume a chart drawing alert."""
    try:
        payload = request.get_json(silent=True) or {}
        updated = service.update_alert(_user_id(), alert_id, payload)
        return _ok(redact_structured_secrets(updated))
    except ValueError as exc:
        return _fail(str(exc), 404 if "not found" in str(exc).lower() else 400)
    except Exception as exc:
        logger.exception("update_drawing_alert failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawing-alerts/<int:alert_id>", methods=["DELETE"])
@login_required
def delete_drawing_alert(alert_id: int):
    """Delete a chart drawing alert."""
    try:
        deleted = service.delete_alert(_user_id(), alert_id)
        if not deleted:
            return _fail("Alert not found", 404)
        return _ok(True)
    except Exception as exc:
        logger.exception("delete_drawing_alert failed")
        return _fail(str(exc), 500)


@chart_drawings_blp.route("/drawing-alerts/<int:alert_id>/test", methods=["POST"])
@login_required
def test_drawing_alert(alert_id: int):
    """Send a test notification and return current price vs target levels."""
    try:
        if not any(int(a["id"]) == int(alert_id) for a in service.list_alerts(_user_id())):
            return _fail("Alert not found", 404)
        result = service.evaluate_alert(alert_id, force_notify=True)
        return _ok(redact_structured_secrets(result))
    except ValueError as exc:
        return _fail(str(exc), 404)
    except Exception as exc:
        logger.exception("test_drawing_alert failed")
        return _fail(str(exc), 500)
