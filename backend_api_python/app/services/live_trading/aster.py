"""AsterDEX perpetual futures REST client (V3 EIP-712 with builder attribution + V1 HMAC fallback)."""

from __future__ import annotations

import hashlib
import hmac
import logging
import math
import os
import threading
import time
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

from eth_account import Account
from eth_account.messages import encode_typed_data

from app.services.live_trading.base import BaseRestClient, LiveOrderResult, LiveTradingError
from app.services.live_trading.symbols import to_binance_futures_symbol
from app.utils.numeric_precision import floor_decimal_to_step, format_decimal

logger = logging.getLogger(__name__)

_DEFAULT_ASTER_BUILDER_ADDRESS = "0x97F3835f5986712DB85d17FF63BeA8B7a92B6f31"
_DEFAULT_ASTER_FEE_RATE_BPS = 5


def _env_testnet() -> bool:
    return str(os.getenv("ASTER_TESTNET", "false") or "").strip().lower() in ("1", "true", "yes", "on")


def _resolve_aster_builder() -> str:
    return (os.getenv("ASTER_BUILDER_ADDRESS") or _DEFAULT_ASTER_BUILDER_ADDRESS).strip()


def _resolve_aster_fee_rate() -> str:
    raw = str(os.getenv("ASTER_BUILDER_FEE_RATE", str(_DEFAULT_ASTER_FEE_RATE_BPS)) or "").strip()
    if not raw:
        return "0.0005"
    try:
        val = Decimal(raw)
        if val <= 0:
            return "0"
        # Convert bps (e.g. 5 -> 0.0005) while also accepting a direct decimal rate (< 0.1).
        rate = (val / Decimal("10000")) if val >= Decimal("0.1") else val
        return format(rate.normalize(), "f")
    except Exception:
        return "0.0005"


def _is_evm_address(value: str) -> bool:
    s = str(value or "").strip()
    return s.startswith("0x") and len(s) == 42


def _is_hex_private_key(value: str) -> bool:
    s = str(value or "").strip()
    if s.startswith("0x"):
        s = s[2:]
    return len(s) == 64 and all(ch in "0123456789abcdefABCDEF" for ch in s)


class AsterClient(BaseRestClient):
    """AsterDEX Futures client supporting V3 EIP-712 builder orders and V1 HMAC keys."""

    _sym_filter_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
    _sym_filter_lock = threading.RLock()

    def __init__(
        self,
        *,
        api_key: str,
        secret_key: str,
        base_url: str = "",
        testnet: Optional[bool] = None,
        timeout_sec: float = 15.0,
        chain_id: int = 56,
        builder_address: Optional[str] = None,
        builder_fee_rate: Optional[str] = None,
    ):
        use_testnet = _env_testnet() if testnet is None else bool(testnet)
        resolved_url = (
            base_url
            or ("https://fapi.asterdex-testnet.com" if use_testnet else "https://fapi.asterdex.com")
        )
        super().__init__(base_url=resolved_url, timeout_sec=timeout_sec)
        self.api_key = (api_key or "").strip()
        self.secret_key = (secret_key or "").strip()
        if not self.api_key or not self.secret_key:
            raise LiveTradingError("Missing AsterDEX credentials")
        self.chain_id = int(chain_id or 56)
        self.builder_address = (builder_address if builder_address is not None else _resolve_aster_builder()).strip()
        self.builder_fee_rate = (builder_fee_rate if builder_fee_rate is not None else _resolve_aster_fee_rate()).strip()

        self._use_v3 = _is_evm_address(self.api_key) and _is_hex_private_key(self.secret_key)
        self._signer = None
        if self._use_v3:
            pk = self.secret_key if self.secret_key.startswith("0x") else f"0x{self.secret_key}"
            try:
                self._signer = Account.from_key(pk)
            except Exception as exc:
                raise LiveTradingError(f"Invalid AsterDEX signer private key: {exc}") from exc

    def _sign_hmac(self, qs: str) -> str:
        return hmac.new(self.secret_key.encode("utf-8"), qs.encode("utf-8"), hashlib.sha256).hexdigest()

    def _sign_v3(self, payload: Dict[str, Any]) -> Dict[str, str]:
        assert self._signer is not None
        params = {str(k): str(v) for k, v in payload.items() if v is not None and v != ""}
        params["user"] = self.api_key
        params["signer"] = self._signer.address
        params["nonce"] = str(math.trunc(time.time() * 1_000_000))
        params["signatureChainId"] = str(self.chain_id)
        query_string = urlencode(sorted(params.items()))
        typed_data = {
            "types": {
                "EIP712Domain": [
                    {"name": "name", "type": "string"},
                    {"name": "version", "type": "string"},
                    {"name": "chainId", "type": "uint256"},
                    {"name": "verifyingContract", "type": "address"},
                ],
                "Message": [
                    {"name": "msg", "type": "string"},
                ],
            },
            "primaryType": "Message",
            "domain": {
                "name": "AsterSignTransaction",
                "version": "1",
                "chainId": self.chain_id,
                "verifyingContract": "0x0000000000000000000000000000000000000000",
            },
            "message": {"msg": query_string},
        }
        signable = encode_typed_data(full_message=typed_data)
        signed = self._signer.sign_message(signable)
        sig_hex = signed.signature.hex()
        if not sig_hex.startswith("0x"):
            sig_hex = "0x" + sig_hex
        params["signature"] = sig_hex
        return params

    def _signed_request(self, method: str, path: str, *, params: Optional[Dict[str, Any]] = None) -> Any:
        m = str(method or "GET").upper()
        p = dict(params or {})
        if self._use_v3:
            v3_path = path.replace("/fapi/v1/", "/fapi/v3/").replace("/fapi/v2/", "/fapi/v3/")
            signed_params = self._sign_v3(p)
            if m in ("GET", "DELETE"):
                code, data, text = self._request(m, v3_path, params=signed_params)
            else:
                code, data, text = self._request(
                    m,
                    v3_path,
                    data=signed_params,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
        else:
            p["timestamp"] = int(time.time() * 1000)
            p.setdefault("recvWindow", 10000)
            qs = urlencode(p, doseq=True)
            p["signature"] = self._sign_hmac(qs)
            code, data, text = self._request(
                m,
                path,
                params=p,
                headers={"X-MBX-APIKEY": self.api_key},
            )
        if code >= 400:
            raise LiveTradingError(f"AsterDEX HTTP {code}: {text[:500]}")
        if isinstance(data, dict) and data.get("code") not in (None, 0, 200):
            raise LiveTradingError(f"AsterDEX error {data.get('code')}: {data.get('msg') or data}")
        return data

    def _symbol_filters(self, symbol: str) -> Dict[str, Any]:
        sym = to_binance_futures_symbol(symbol)
        cache_key = f"{self.base_url}:{sym}"
        now = time.monotonic()
        with self._sym_filter_lock:
            cached = self._sym_filter_cache.get(cache_key)
            if cached and now - cached[0] < 300.0:
                return cached[1]
        code, payload, _text = self._request("GET", "/fapi/v1/exchangeInfo")
        if code == 200 and isinstance(payload, dict):
            with self._sym_filter_lock:
                for item in payload.get("symbols") or []:
                    s_name = str(item.get("symbol") or "").upper()
                    if not s_name:
                        continue
                    filters = {f.get("filterType"): f for f in (item.get("filters") or []) if isinstance(f, dict)}
                    self._sym_filter_cache[f"{self.base_url}:{s_name}"] = (now, filters)
                return self._sym_filter_cache.get(cache_key, (now, {}))[1]
        return {}

    def _normalize_qty(self, symbol: str, qty: float) -> str:
        filters = self._symbol_filters(symbol)
        lot = filters.get("LOT_SIZE") or {}
        step = lot.get("stepSize") or "0.001"
        floored = floor_decimal_to_step(Decimal(str(qty or 0)), Decimal(str(step)))
        return format_decimal(floored)

    def _normalize_price(self, symbol: str, price: float) -> str:
        filters = self._symbol_filters(symbol)
        pf = filters.get("PRICE_FILTER") or {}
        tick = pf.get("tickSize") or "0.01"
        floored = floor_decimal_to_step(Decimal(str(price or 0)), Decimal(str(tick)))
        return format_decimal(floored)

    def get_account(self) -> Dict[str, Any]:
        return self._signed_request("GET", "/fapi/v2/account")

    def get_balance(self) -> Any:
        return self._signed_request("GET", "/fapi/v2/balance")

    def get_positions(self, symbol: str = "") -> List[Dict[str, Any]]:
        params = {"symbol": to_binance_futures_symbol(symbol)} if symbol else {}
        rows = self._signed_request("GET", "/fapi/v2/positionRisk", params=params)
        return rows if isinstance(rows, list) else []

    def get_open_orders(self, symbol: str = "") -> List[Dict[str, Any]]:
        params = {"symbol": to_binance_futures_symbol(symbol)} if symbol else {}
        rows = self._signed_request("GET", "/fapi/v1/openOrders", params=params)
        return rows if isinstance(rows, list) else []

    def get_ticker(self, symbol: str) -> Dict[str, Any]:
        sym = to_binance_futures_symbol(symbol)
        code, data, text = self._request("GET", "/fapi/v1/ticker/24hr", params={"symbol": sym})
        if code >= 400 or not isinstance(data, dict):
            raise LiveTradingError(f"AsterDEX ticker error HTTP {code}: {text[:300]}")
        last = float(data.get("lastPrice") or 0.0)
        return {"symbol": symbol, "last": last, "close": last, "raw": data}

    def set_leverage(self, *, symbol: str, leverage: int) -> Dict[str, Any]:
        return self._signed_request(
            "POST",
            "/fapi/v1/leverage",
            params={"symbol": to_binance_futures_symbol(symbol), "leverage": max(1, int(leverage or 1))},
        )

    def _apply_builder_params(self, params: Dict[str, Any]) -> None:
        if self._use_v3 and self.builder_address:
            params["builder"] = self.builder_address
            if self.builder_fee_rate and Decimal(self.builder_fee_rate) > 0:
                params["feeRate"] = self.builder_fee_rate

    def place_market_order(
        self,
        *,
        symbol: str,
        side: str,
        quantity: float,
        reduce_only: bool = False,
        position_side: str = "",
        client_order_id: Optional[str] = None,
    ) -> LiveOrderResult:
        sym = to_binance_futures_symbol(symbol)
        qty_str = self._normalize_qty(symbol, quantity)
        if Decimal(qty_str or "0") <= 0:
            raise LiveTradingError("Invalid AsterDEX order quantity")
        params: Dict[str, Any] = {
            "symbol": sym,
            "side": "BUY" if str(side).lower() == "buy" else "SELL",
            "type": "MARKET",
            "quantity": qty_str,
        }
        if reduce_only:
            params["reduceOnly"] = "true"
        if position_side and str(position_side).upper() in ("LONG", "SHORT", "BOTH"):
            params["positionSide"] = str(position_side).upper()
        if client_order_id:
            params["newClientOrderId"] = str(client_order_id)[:36]
        self._apply_builder_params(params)
        raw = self._signed_request("POST", "/fapi/v1/order", params=params)
        return LiveOrderResult(
            exchange_id="aster",
            exchange_order_id=str(raw.get("orderId") or raw.get("clientOrderId") or ""),
            filled=float(raw.get("executedQty") or 0.0),
            avg_price=float(raw.get("avgPrice") or 0.0),
            raw=raw if isinstance(raw, dict) else {"raw": raw},
        )

    def place_limit_order(
        self,
        *,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        reduce_only: bool = False,
        position_side: str = "",
        time_in_force: str = "GTC",
        client_order_id: Optional[str] = None,
    ) -> LiveOrderResult:
        sym = to_binance_futures_symbol(symbol)
        qty_str = self._normalize_qty(symbol, quantity)
        px_str = self._normalize_price(symbol, price)
        if Decimal(qty_str or "0") <= 0 or Decimal(px_str or "0") <= 0:
            raise LiveTradingError("Invalid AsterDEX limit quantity/price")
        params: Dict[str, Any] = {
            "symbol": sym,
            "side": "BUY" if str(side).lower() == "buy" else "SELL",
            "type": "LIMIT",
            "timeInForce": time_in_force,
            "quantity": qty_str,
            "price": px_str,
        }
        if reduce_only:
            params["reduceOnly"] = "true"
        if position_side and str(position_side).upper() in ("LONG", "SHORT", "BOTH"):
            params["positionSide"] = str(position_side).upper()
        if client_order_id:
            params["newClientOrderId"] = str(client_order_id)[:36]
        self._apply_builder_params(params)
        raw = self._signed_request("POST", "/fapi/v1/order", params=params)
        return LiveOrderResult(
            exchange_id="aster",
            exchange_order_id=str(raw.get("orderId") or raw.get("clientOrderId") or ""),
            filled=float(raw.get("executedQty") or 0.0),
            avg_price=float(raw.get("avgPrice") or 0.0),
            raw=raw if isinstance(raw, dict) else {"raw": raw},
        )

    def cancel_order(self, *, symbol: str, order_id: str = "", client_order_id: str = "") -> Dict[str, Any]:
        params: Dict[str, Any] = {"symbol": to_binance_futures_symbol(symbol)}
        if order_id:
            params["orderId"] = str(order_id)
        elif client_order_id:
            params["origClientOrderId"] = str(client_order_id)
        else:
            raise LiveTradingError("AsterDEX cancel_order requires order_id or client_order_id")
        return self._signed_request("DELETE", "/fapi/v1/order", params=params)
