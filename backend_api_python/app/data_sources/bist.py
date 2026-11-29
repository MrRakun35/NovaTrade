"""BIST (Borsa Istanbul) equities, indices (TL/USD), and VIOP futures data source."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import requests
import yfinance as yf

from app.data_sources.base import BaseDataSource, TIMEFRAME_SECONDS
from app.utils.logger import get_logger

logger = get_logger(__name__)

_BIST_SYMBOL_RE = re.compile(r"^[A-Z0-9]{1,16}(?:/(?:TL|USD)|1!)?$")

_INDEX_BASE_MAP: Dict[str, str] = {
    "XU100/TL": "XU100.IS",
    "XU030/TL": "XU030.IS",
    "XU100/USD": "XU100.IS",
    "XU030/USD": "XU030.IS",
    "XBANK/TL": "XBANK.IS",
    "XUSIN/TL": "XUSIN.IS",
    "XBANK/USD": "XBANK.IS",
    "XUSIN/USD": "XUSIN.IS",
}

_VIOP_UNDERLYING_MAP: Dict[str, str] = {
    "XU030D1!": "XU030.IS",
    "X10XBD1!": "XU030.IS",
    "USDTRY1!": "USDTRY=X",
    "EURTRY1!": "EURTRY=X",
    "EURUSD1!": "EURUSD=X",
    "GBPUSD1!": "GBPUSD=X",
    "RUBTRY1!": "RUBTRY=X",
    "CNHTRY1!": "CNYTRY=X",
    "XAUUSD1!": "GC=F",
    "XAUTRY1!": "GC=F",  # Converted to TRY/gram using USDTRY=X / 31.1034768
}

_TROY_OUNCE_GRAMS = 31.1034768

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
    """Borsa Istanbul (BIST) equities, TL/USD indices, and VIOP futures (15-min delayed)."""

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
        if raw in ("XU100", "XU030", "XBANK", "XUSIN"):
            return f"{raw}/TL"
        if not _BIST_SYMBOL_RE.match(raw):
            return ""
        return raw

    @classmethod
    def _is_usd_index(cls, norm: str) -> bool:
        return norm.endswith("/USD") and norm in _INDEX_BASE_MAP

    @classmethod
    def _is_viop_future(cls, norm: str) -> bool:
        return norm.endswith("1!")

    @classmethod
    def _yahoo_ticker(cls, symbol: str) -> str:
        norm = cls._normalize_symbol(symbol)
        if not norm:
            return ""
        if norm in _INDEX_BASE_MAP:
            return _INDEX_BASE_MAP[norm]
        if norm in _VIOP_UNDERLYING_MAP:
            return _VIOP_UNDERLYING_MAP[norm]
        if norm.endswith("1!"):
            base = norm[:-2]
            return f"{base}.IS" if base else ""
        return f"{norm}.IS"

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

    @staticmethod
    def _fetch_viop_tv_quote(norm: str) -> Optional[Dict[str, Any]]:
        """Fetch live 15-min delayed BIST VIOP quote from TradingView futures scanner."""
        try:
            resp = requests.post(
                "https://scanner.tradingview.com/futures/scan",
                json={
                    "symbols": {"tickers": [f"BIST:{norm}"]},
                    "columns": ["name", "close", "open", "high", "low", "change", "volume"],
                },
                timeout=8,
                headers={"User-Agent": "NovaTrade/1.0"},
            )
            resp.raise_for_status()
            data = (resp.json() or {}).get("data") or []
            if not data:
                return None
            cols = data[0].get("d") or []
            close_p = float(cols[1]) if len(cols) > 1 and cols[1] is not None else 0.0
            if close_p <= 0:
                return None
            open_p = float(cols[2]) if len(cols) > 2 and cols[2] is not None else close_p
            high_p = float(cols[3]) if len(cols) > 3 and cols[3] is not None else close_p
            low_p = float(cols[4]) if len(cols) > 4 and cols[4] is not None else close_p
            pct = float(cols[5]) if len(cols) > 5 and cols[5] is not None else 0.0
            prev_close = close_p / (1.0 + pct / 100.0) if (1.0 + pct / 100.0) != 0 else close_p
            change = close_p - prev_close
            return {
                "symbol": norm,
                "last": round(close_p, 4),
                "close": round(close_p, 4),
                "open": round(open_p, 4),
                "high": round(high_p, 4),
                "low": round(low_p, 4),
                "previousClose": round(prev_close, 4),
                "change": round(change, 4),
                "changePercent": round(pct, 2),
                "quote_time": 0,
                "quote_source": "tradingview:bist-viop",
            }
        except Exception as exc:
            logger.debug("BIST VIOP TradingView quote failed for %s: %s", norm, exc)
            return None

    @staticmethod
    def _history_to_rows(hist) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        if hist is None or hist.empty:
            return rows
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
        return rows

    @staticmethod
    def _apply_fx_ratio(
        base_rows: List[Dict[str, Any]],
        fx_rows: List[Dict[str, Any]],
        *,
        divide: bool = True,
        scale: float = 1.0,
    ) -> List[Dict[str, Any]]:
        """Align base OHLCV bars with USDTRY=X by nearest preceding timestamp."""
        if not base_rows or not fx_rows:
            return []
        fx_sorted = sorted(fx_rows, key=lambda r: r["time"])
        out: List[Dict[str, Any]] = []
        fi = 0
        fx_len = len(fx_sorted)
        for row in base_rows:
            ts = row["time"]
            while fi + 1 < fx_len and fx_sorted[fi + 1]["time"] <= ts:
                fi += 1
            fx_rate = float(fx_sorted[fi]["close"] or 0.0)
            if fx_rate <= 0:
                continue
            factor = (scale / fx_rate) if divide else (fx_rate * scale)
            out.append({
                "time": ts,
                "open": round(row["open"] * factor, 4),
                "high": round(row["high"] * factor, 4),
                "low": round(row["low"] * factor, 4),
                "close": round(row["close"] * factor, 4),
                "volume": row["volume"],
            })
        return out

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        limit: int,
        before_time: Optional[int] = None,
        after_time: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        norm = self._normalize_symbol(symbol)
        yticker = self._yahoo_ticker(norm)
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
        rows = self._history_to_rows(hist)
        if not rows:
            return []

        if self._is_usd_index(norm) or norm == "XAUTRY1!":
            try:
                fx_hist = yf.Ticker("USDTRY=X").history(period=period, interval=yf_interval, auto_adjust=False)
                fx_rows = self._history_to_rows(fx_hist)
                if not fx_rows:
                    fx_hist = yf.Ticker("USDTRY=X").history(period="max", interval="1d", auto_adjust=False)
                    fx_rows = self._history_to_rows(fx_hist)
                if fx_rows:
                    if norm == "XAUTRY1!":
                        rows = self._apply_fx_ratio(rows, fx_rows, divide=False, scale=1.0 / _TROY_OUNCE_GRAMS)
                    else:
                        rows = self._apply_fx_ratio(rows, fx_rows, divide=True, scale=1.0)
            except Exception as exc:
                logger.warning("BIST FX conversion failed for %s: %s", norm, exc)
                return []

        if tf == "4H" and rows:
            rows = self._resample(rows, TIMEFRAME_SECONDS["4H"])

        return self.filter_and_limit(
            rows,
            limit=lim,
            before_time=before_time,
            after_time=after_time,
            truncate=(after_time is None),
        )

    def _get_yf_ticker_raw(self, yticker: str) -> Dict[str, Any]:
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
        return {
            "last": last,
            "prev_close": prev_close,
            "open": open_p or last,
            "high": high or last,
            "low": low or last,
            "quote_time": quote_time,
        }

    def get_ticker(self, symbol: str) -> Dict[str, Any]:
        norm = self._normalize_symbol(symbol)
        if not norm:
            return {"last": 0, "symbol": symbol}

        if self._is_viop_future(norm):
            tv_quote = self._fetch_viop_tv_quote(norm)
            if tv_quote is not None:
                return tv_quote

        yticker = self._yahoo_ticker(norm)
        if not yticker:
            return {"last": 0, "symbol": norm}
        try:
            raw = self._get_yf_ticker_raw(yticker)
            last = raw["last"]
            prev_close = raw["prev_close"]
            open_p = raw["open"]
            high = raw["high"]
            low = raw["low"]
            quote_time = raw["quote_time"]

            if self._is_usd_index(norm) or norm == "XAUTRY1!":
                fx = self._get_yf_ticker_raw("USDTRY=X")
                fx_last = fx["last"]
                fx_prev = fx["prev_close"] or fx_last
                if fx_last <= 0:
                    return {"last": 0, "symbol": norm}
                if norm == "XAUTRY1!":
                    last = last * fx_last / _TROY_OUNCE_GRAMS
                    prev_close = prev_close * fx_prev / _TROY_OUNCE_GRAMS if prev_close > 0 else last
                    open_p = open_p * fx_last / _TROY_OUNCE_GRAMS
                    high = high * fx_last / _TROY_OUNCE_GRAMS
                    low = low * fx_last / _TROY_OUNCE_GRAMS
                else:
                    last = last / fx_last
                    prev_close = (prev_close / fx_prev) if (prev_close > 0 and fx_prev > 0) else last
                    open_p = open_p / fx_last
                    high = high / fx_last
                    low = low / fx_last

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
