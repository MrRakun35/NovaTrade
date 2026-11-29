"""Logical-asset watchlist business logic."""

import re
from typing import Optional

from app.services.market.assets import AssetResolutionError, get_asset_capabilities, get_market_asset
from app.utils.db import get_db_connection

VALID_MARKETS = frozenset({
    "Crypto", "USStock", "CNStock", "HKStock", "BIST", "Forex", "Futures", "MOEX",
})
CN_A_SHARE_PATTERN = re.compile(r"^\d{6}$")

BIST30_SYMBOLS: tuple[str, ...] = (
    "AKBNK", "ALARK", "ASELS", "ASTOR", "BIMAS", "BRSAN", "DOAS", "EKGYO",
    "ENKAI", "EREGL", "FROTO", "GARAN", "GUBRF", "HEKTS", "ISCTR", "KCHOL",
    "KONTR", "KOZAL", "KRDMD", "MGROS", "ODAS", "OYAKC", "PETKM", "PGSUS",
    "SAHOL", "SASA", "SISE", "TCELL", "THYAO", "TOASO", "TTKOM", "TUPRS",
    "ULKER", "YKBNK",
)

BIST100_SYMBOLS: tuple[str, ...] = (
    *BIST30_SYMBOLS,
    "AEFES", "AGHOL", "AKCNS", "AKFGY", "AKFYE", "AKSA", "AKSEN", "ALFAS",
    "ANSGR", "ARCLK", "ARDYZ", "BERA", "BFREN", "BIENY", "BOBET", "BRYAT",
    "BTCIM", "CANTE", "CCOLA", "CIMSA", "CWENE", "ECILC", "ECZYT", "EGEEN",
    "ENERY", "ENJSA", "EUPWR", "EUREN", "GENIL", "GESAN", "GOLTS", "GWIND",
    "HALKB", "HTTBT", "IPEKE", "ISGYO", "ISMEN", "IZENR", "KAYSE", "KCAER",
    "KLKIM", "KLSER", "KONYA", "KOZAA", "MAVI", "MIATK", "MPARK", "OTKAR",
    "PAPIL", "QUAGR", "REEDR", "RGYAS", "SDTTR", "SKBNK", "SMRTG", "SOKM",
    "TABGD", "TAVHL", "TKFEN", "TMSN", "TSKB", "TTRAK", "TUKAS", "TURSG",
    "VAKBN", "VESBE", "VESTL", "YEOTK", "YYLGD", "ZOREN",
)


def normalize_symbol(symbol: str) -> str:
    return (symbol or "").strip().upper()


def validate_watchlist_pair(market: str, symbol: str) -> Optional[str]:
    """Validate a market/symbol pair before resolving it to a logical asset."""
    if market not in VALID_MARKETS:
        return f"Unsupported market '{market}'. Must be one of: {', '.join(sorted(VALID_MARKETS))}"
    if not symbol:
        return "Empty symbol"
    if CN_A_SHARE_PATTERN.match(symbol) and market != "CNStock":
        return f"Symbol '{symbol}' looks like a Chinese A-share code; market must be CNStock, not {market}"
    if symbol.endswith(".HK") and market != "HKStock":
        return f"Symbol '{symbol}' looks like a Hong Kong stock; market must be HKStock, not {market}"
    if market == "Crypto" and "/" not in symbol:
        return f"Crypto symbol '{symbol}' must be a BASE/QUOTE pair (e.g. BTC/USDT)."
    return None


def list_watchlist(user_id: int) -> list[dict]:
    """Return user-selected logical assets without venue or product bindings."""
    with get_db_connection() as db:
        cur = db.cursor()
        cur.execute(
            """
            SELECT w.id, w.asset_id, a.asset_key, a.market, a.symbol, a.name,
                   a.asset_class, a.product_type, a.underlying_market,
                   a.underlying_symbol, w.created_at, w.updated_at
            FROM qd_watchlist w
            JOIN qd_market_assets a ON a.id = w.asset_id AND a.is_active = 1
            WHERE w.user_id = ?
            ORDER BY w.id DESC
            """,
            (user_id,),
        )
        rows = [dict(row) for row in (cur.fetchall() or [])]
        cur.close()

    asset_ids = [int(row["asset_id"]) for row in rows if int(row.get("asset_id") or 0) > 0]
    caps_by_asset: dict[int, dict[str, set]] = {}
    if asset_ids:
        with get_db_connection() as db:
            cur = db.cursor()
            placeholders = ",".join("?" for _ in asset_ids)
            cur.execute(
                f"""
                SELECT asset_id, exchange AS exchange_id, market_type
                FROM qd_market_symbols
                WHERE asset_id IN ({placeholders}) AND is_active = 1
                """,
                tuple(asset_ids),
            )
            for sym_row in cur.fetchall() or []:
                aid = int(sym_row.get("asset_id") or 0)
                bucket = caps_by_asset.setdefault(aid, {"market_types": set(), "exchange_ids": set(), "count": 0})
                mt = str(sym_row.get("market_type") or "").strip().lower()
                ex = str(sym_row.get("exchange_id") or "").strip().lower()
                if mt:
                    bucket["market_types"].add(mt)
                if ex:
                    bucket["exchange_ids"].add(ex)
                bucket["count"] += 1
            cur.close()

    for row in rows:
        bucket = caps_by_asset.get(int(row.get("asset_id") or 0))
        if bucket:
            row["market_types"] = sorted(bucket["market_types"])
            row["exchange_ids"] = sorted(bucket["exchange_ids"])
            row["product_count"] = int(bucket["count"])
        else:
            row["market_types"] = []
            row["exchange_ids"] = []
            row["product_count"] = 0
    return rows


BIST_INDEX_SYMBOLS: tuple[str, ...] = (
    "XU100/TL",
    "XU030/TL",
    "XU100/USD",
    "XU030/USD",
)

BIST_VIOP_PRIORITY: tuple[str, ...] = (
    "XU030D1!",
    "USDTRY1!",
    "EURTRY1!",
    "XAUTRY1!",
    "XAUUSD1!",
    "THYAO1!",
    "GARAN1!",
    "AKBNK1!",
    "ISCTR1!",
    "YKBNK1!",
    "ASELS1!",
    "SISE1!",
    "SAHOL1!",
    "EREGL1!",
)


def add_bist_group_to_watchlist(user_id: int, group: str) -> dict:
    """Bulk-add BIST 30, BIST 100, Endeks (index), Vadeli (futures), or all BIST symbols."""
    key = str(group or "").strip().lower()
    if key not in {"bist30", "bist100", "all", "index", "futures"}:
        raise ValueError("market.invalidBistGroup")

    with get_db_connection() as db:
        cur = db.cursor()
        cur.execute(
            """
            SELECT id AS asset_id, UPPER(symbol) AS symbol, COALESCE(asset_class, '') AS asset_class
            FROM qd_market_assets
            WHERE market = 'BIST' AND is_active = 1
            ORDER BY symbol ASC, id ASC
            """
        )
        all_rows = [dict(r) for r in (cur.fetchall() or [])]

        by_symbol = {str(r["symbol"]): int(r["asset_id"]) for r in all_rows if r.get("symbol")}
        if key == "index":
            pool_rows = [
                r for r in all_rows
                if str(r.get("symbol") or "") in BIST_INDEX_SYMBOLS
                or str(r.get("asset_class") or "").lower() == "index"
            ]
            target_limit = len(pool_rows)
            preferred = BIST_INDEX_SYMBOLS
        elif key == "futures":
            pool_rows = [
                r for r in all_rows
                if str(r.get("symbol") or "").endswith("1!")
                or str(r.get("asset_class") or "").lower() == "future"
            ]
            target_limit = len(pool_rows)
            preferred = BIST_VIOP_PRIORITY
        elif key == "bist30":
            pool_rows = [
                r for r in all_rows
                if not str(r.get("symbol") or "").endswith("1!")
                and "/" not in str(r.get("symbol") or "")
            ]
            target_limit = 30
            preferred = BIST30_SYMBOLS
        elif key == "bist100":
            pool_rows = [
                r for r in all_rows
                if not str(r.get("symbol") or "").endswith("1!")
                and "/" not in str(r.get("symbol") or "")
            ]
            target_limit = 100
            preferred = BIST100_SYMBOLS
        else:
            pool_rows = all_rows
            target_limit = len(all_rows)
            preferred = ()

        selected: list[tuple[int, str]] = []
        seen_ids: set[int] = set()
        for sym in preferred:
            aid = by_symbol.get(sym)
            if aid and aid not in seen_ids:
                selected.append((aid, sym))
                seen_ids.add(aid)
                if len(selected) >= target_limit:
                    break
        if len(selected) < target_limit:
            for r in pool_rows:
                aid = int(r["asset_id"])
                sym = str(r["symbol"])
                if aid not in seen_ids:
                    selected.append((aid, sym))
                    seen_ids.add(aid)
                    if len(selected) >= target_limit:
                        break

        for aid, _sym in selected:
            cur.execute(
                """
                INSERT INTO qd_watchlist (user_id, asset_id, created_at, updated_at)
                VALUES (?, ?, NOW(), NOW())
                ON CONFLICT (user_id, asset_id) DO UPDATE SET updated_at = NOW()
                """,
                (user_id, aid),
            )
        db.commit()
        cur.close()

    return {
        "group": key,
        "added": len(selected),
        "symbols": [sym for _aid, sym in selected],
    }


def add_watchlist_item(
    user_id: int,
    *,
    asset_id: int = 0,
) -> tuple[bool, str]:
    """Persist one catalog-backed logical asset."""
    if int(asset_id or 0) <= 0:
        return False, "market.assetIdRequired"

    try:
        asset = get_market_asset(asset_id=int(asset_id))
    except AssetResolutionError as exc:
        return False, str(exc)
    if not asset:
        return False, "market.assetNotFound"
    if asset.get('market') == 'Futures':
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime('%Y%m%d')
        contexts = get_asset_capabilities(int(asset['asset_id'])).get('contexts') or []
        def active_contract(context):
            meta = context.get('product_meta') or {}
            expiry = str(meta.get('expiry') or '')
            last_trade = str(meta.get('last_trade_date') or expiry).replace('-', '')
            return bool(re.fullmatch(r'\d{8}', expiry) and expiry >= today and last_trade >= today)
        if not any(active_contract(context) for context in contexts):
            return False, "market.assetNotFound"

    with get_db_connection() as db:
        cur = db.cursor()
        cur.execute(
            """
            INSERT INTO qd_watchlist (user_id, asset_id, created_at, updated_at)
            VALUES (?, ?, NOW(), NOW())
            ON CONFLICT (user_id, asset_id) DO UPDATE SET updated_at = NOW()
            """,
            (user_id, asset["asset_id"]),
        )
        db.commit()
        cur.close()
    return True, "success"


def remove_watchlist_item(
    user_id: int,
    *,
    asset_id: int = 0,
) -> bool:
    """Remove one logical asset from the user's watchlist."""
    resolved_asset_id = int(asset_id or 0)
    if resolved_asset_id <= 0:
        return False

    with get_db_connection() as db:
        cur = db.cursor()
        cur.execute(
            "DELETE FROM qd_watchlist WHERE user_id = ? AND asset_id = ?",
            (user_id, resolved_asset_id),
        )
        deleted = int(cur.rowcount or 0)
        db.commit()
        cur.close()
    return deleted > 0


def get_user_watchlist_pairs(user_id: int) -> list[dict]:
    """Return logical assets for quote-source resolution."""
    with get_db_connection() as db:
        cur = db.cursor()
        cur.execute(
            """
            SELECT a.id AS asset_id, a.market, a.symbol, a.product_type,
                   a.underlying_market, a.underlying_symbol
            FROM qd_watchlist w
            JOIN qd_market_assets a ON a.id = w.asset_id AND a.is_active = 1
            WHERE w.user_id = ?
            ORDER BY w.id DESC
            """,
            (user_id,),
        )
        rows = [dict(row) for row in (cur.fetchall() or [])]
        cur.close()
    return rows
