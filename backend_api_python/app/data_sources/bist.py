"""BIST (Borsa Istanbul) equities data source (15-minute delayed via Yahoo Finance)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import yfinance as yf

from app.data_sources.base import BaseDataSource, TIMEFRAME_SECONDS
from app.utils.logger import get_logger

logger = get_logger(__name__)

_BIST_TICKER_RE = re.compile(r"^[A-Z0-9]{1,16}$")

_INTERVAL_MAP: Dict[str, tuple[str, str]] = {
    "1m": ("1m", "7d"),
    "5m": ("5m", "60d"),
    "15m": ("15m", "60d"),
    "30m": ("30m", "60d"),
    "1H": ("60m", "730d"),
    "4H": ("60m", "730d"),
    "1D": ("1d", "max"),
    "1W": ("1wk", "max"),
}


class BISTDataSource(BaseDataSource):
    """Borsa Istanbul (BIST) equities data source (15-min delayed OHLCV & ticker)."""

    name = "BIST/yfinance"

    @staticmethod
    def _normalize_symbol(symbol: str) -> str:
        raw = str(symbol or "").strip().upper()
        if not raw:
            return ""
        if ":" in raw:
            raw = raw.split(":", 1)[-1].strip()
        if "@" in raw:
            raw = raw.split("@", 1)[0].strip()
        if raw.endswith(".IS"):
            raw = raw[:-3]
        if not _BIST_TICKER_RE.match(raw):
            return ""
        return raw

    @classmethod
    def _yahoo_ticker(cls, symbol: str) -> str:
        norm = cls._normalize_symbol(symbol)
        return f"{norm}.IS" if norm else ""

    @staticmethod
    def _resample(klines: List[Dict[str, Any]], target_seconds: int) -> List[Dict[str, Any]]:
        if not klines or target_seconds <= 0:
            return klines
        out: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None
        bucket_start = -1
        for k in klines:
            ts = int(k["time"])
            bucket = ts - (ts % target_seconds)
            if current is None or bucket != bucket_start:
                if current is not None:
                    out.append(current)
                current = {
                    "time": bucket,
                    "open": k["open"],
                    "high": k["high"],
                    "low": k["low"],
                    "close": k["close"],
                    "volume": k["volume"],
                }
                bucket_start = bucket
            else:
                current["high"] = max(current["high"], k["high"])
                current["low"] = min(current["low"], k["low"])
                current["close"] = k["close"]
                current["volume"] = round(current["volume"] + k["volume"], 2)
        if current is not None:
            out.append(current)
        return out

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        limit: int,
        before_time: Optional[int] = None,
        after_time: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        yticker = self._yahoo_ticker(symbol)
        if not yticker:
            return []
        tf = timeframe if timeframe in _INTERVAL_MAP else "1D"
        yf_interval, period = _INTERVAL_MAP[tf]
        lim = max(int(limit or 300), 1)
        try:
            hist = yf.Ticker(yticker).history(period=period, interval=yf_interval, auto_adjust=False)
        except Exception as exc:
            logger.warning("BIST yfinance history failed for %s (%s): %s", yticker, tf, exc)
            return []
        if hist is None or hist.empty:
            return []

        rows: List[Dict[str, Any]] = []
        for idx, row in hist.iterrows():
            try:
                ts = int(idx.timestamp())
                open_p = float(row["Open"])
                high_p = float(row["High"])
                low_p = float(row["Low"])
                close_p = float(row["Close"])
                vol = float(row.get("Volume") or 0.0)
                if any(v != v for v in (open_p, high_p, low_p, close_p)):
                    continue
                rows.append({
                    "time": ts,
                    "open": round(open_p, 4),
                    "high": round(high_p, 4),
                    "low": round(low_p, 4),
                    "close": round(close_p, 4),
                    "volume": round(vol if vol == vol else 0.0, 2),
                })
            except Exception:
                continue

        if tf == "4H" and rows:
            rows = self._resample(rows, TIMEFRAME_SECONDS["4H"])

        return self.filter_and_limit(
            rows,
            limit=lim,
            before_time=before_time,
            after_time=after_time,
            truncate=(after_time is None),
        )

    def get_ticker(self, symbol: str) -> Dict[str, Any]:
        norm = self._normalize_symbol(symbol)
        yticker = f"{norm}.IS" if norm else ""
        if not yticker:
            return {"last": 0, "symbol": symbol}
        try:
            ticker = yf.Ticker(yticker)
            last = 0.0
            prev_close = 0.0
            high = 0.0
            low = 0.0
            open_p = 0.0
            quote_time = 0
            try:
                fi = ticker.fast_info
                last = float(getattr(fi, "last_price", 0) or 0)
                prev_close = float(getattr(fi, "previous_close", 0) or 0)
                high = float(getattr(fi, "day_high", 0) or 0)
                low = float(getattr(fi, "day_low", 0) or 0)
                open_p = float(getattr(fi, "open", 0) or 0)
            except Exception:
                pass
            if last <= 0:
                hist = ticker.history(period="5d", interval="15m")
                if hist is None or hist.empty:
                    hist = ticker.history(period="5d", interval="1d")
                if hist is not None and not hist.empty:
                    latest = hist.iloc[-1]
                    last = float(latest["Close"])
                    open_p = open_p or float(latest["Open"])
                    high = high or float(latest["High"])
                    low = low or float(latest["Low"])
                    quote_time = int(hist.index[-1].timestamp())
                    if prev_close <= 0 and len(hist) >= 2:
                        prev_close = float(hist.iloc[-2]["Close"])
            change = (last - prev_close) if (last > 0 and prev_close > 0) else 0.0
            pct = (change / prev_close * 100.0) if prev_close > 0 else 0.0
            return {
                "symbol": norm,
                "last": round(last, 4),
                "close": round(last, 4),
                "open": round(open_p or last, 4),
                "high": round(high or last, 4),
                "low": round(low or last, 4),
                "previousClose": round(prev_close or last, 4),
                "change": round(change, 4),
                "changePercent": round(pct, 2),
                "quote_time": quote_time,
                "quote_source": "yfinance:15m-delayed",
            }
        except Exception as exc:
            logger.warning("BIST ticker failed for %s: %s", yticker, exc)
            return {"last": 0, "symbol": norm or symbol}
