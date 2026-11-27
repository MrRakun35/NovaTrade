"""Rota (Orderly Network) perpetual futures REST client with Ed25519 signing."""

from __future__ import annotations

import base64
import logging
import os
import threading
import time
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from eth_utils import keccak

from app.services.live_trading.base import BaseRestClient, LiveOrderResult, LiveTradingError
from app.utils.numeric_precision import floor_decimal_to_step, format_decimal

logger = logging.getLogger(__name__)

_DEFAULT_ROTA_BROKER_ID = "rota_dex"
_BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_BASE58_INDEX = {ch: idx for idx, ch in enumerate(_BASE58_ALPHABET)}


def _env_testnet() -> bool:
    return str(os.getenv("ROTA_TESTNET", "false") or "").strip().lower() in ("1", "true", "yes", "on")


def _resolve_rota_broker_id() -> str:
    return (os.getenv("ROTA_BROKER_ID") or _DEFAULT_ROTA_BROKER_ID).strip() or _DEFAULT_ROTA_BROKER_ID


def _b58decode(value: str) -> bytes:
    s = str(value or "").strip()
    if s.startswith("ed25519:"):
        s = s.split(":", 1)[1].strip()
    if not s:
        raise ValueError("Empty Base58 key")
    num = 0
    for ch in s:
        if ch not in _BASE58_INDEX:
            raise ValueError(f"Invalid Base58 character: {ch!r}")
        num = num * 58 + _BASE58_INDEX[ch]
    raw = num.to_bytes((num.bit_length() + 7) // 8, "big") if num > 0 else b""
    leading_zeros = len(s) - len(s.lstrip("1"))
    return (b"\x00" * leading_zeros) + raw


def derive_orderly_account_id(wallet_address: str, broker_id: str) -> str:
    """Derive Orderly account ID from EVM wallet address and broker_id."""
    addr = str(wallet_address or "").strip().lower()
    if not (addr.startswith("0x") and len(addr) == 42):
        raise LiveTradingError("Invalid EVM wallet address for Orderly account derivation")
    addr_bytes = bytes.fromhex(addr[2:])
    padded_addr = b"\x00" * 12 + addr_bytes
    broker_hash = keccak(str(broker_id).encode("utf-8"))
    return "0x" + keccak(padded_addr + broker_hash).hex()


def _to_orderly_symbol(symbol: str) -> str:
    s = str(symbol or "").strip().upper()
    if s.startswith("PERP_"):
        return s
    if ":" in s:
        s = s.split(":", 1)[0]
    if "/" in s:
        base, quote = s.split("/", 1)
    else:
        base, quote = s, "USDC"
        for q in ("USDC", "USDT", "USD"):
            if s.endswith(q) and len(s) > len(q):
                base, quote = s[: -len(q)], q
                break
    # Orderly perpetuals settle in USDC
    if quote == "USDT":
        quote = "USDC"
    return f"PERP_{base}_{quote}"


class RotaOrderlyClient(BaseRestClient):
    """Orderly Network client configured for ROTA (broker_id=rota_dex)."""

    _info_cache: Dict[str, Tuple[float, Dict[str, Dict[str, Any]]]] = {}
    _info_lock = threading.RLock()

    def __init__(
        self,
        *,
        api_key: str,
        secret_key: str,
        account_id: str = "",
        broker_id: Optional[str] = None,
        base_url: str = "",
        testnet: Optional[bool] = None,
        timeout_sec: float = 15.0,
    ):
        use_testnet = _env_testnet() if testnet is None else bool(testnet)
        resolved_url = (
            base_url
            or ("https://testnet-api-evm.orderly.org" if use_testnet else "https://api-evm.orderly.org")
        )
        super().__init__(base_url=resolved_url, timeout_sec=timeout_sec)
        self.broker_id = (broker_id if broker_id is not None else _resolve_rota_broker_id()).strip()
        self.orderly_key = (api_key or "").strip()
        if self.orderly_key and not self.orderly_key.startswith("ed25519:"):
            self.orderly_key = f"ed25519:{self.orderly_key}"
        self.orderly_secret = (secret_key or "").strip()
        raw_account = (account_id or "").strip()
        if not self.orderly_key or not self.orderly_secret or not raw_account:
            raise LiveTradingError(
                "Missing Rota (Orderly) credentials: orderly_key (api_key), "
                "orderly_secret (secret_key), and account_id/wallet (passphrase)"
            )
        if raw_account.startswith("0x") and len(raw_account) == 42:
            self.orderly_account_id = derive_orderly_account_id(raw_account, self.broker_id)
        else:
            self.orderly_account_id = raw_account

        try:
            key_bytes = _b58decode(self.orderly_secret)
            if len(key_bytes) == 64:
                key_bytes = key_bytes[:32]
            if len(key_bytes) != 32:
                raise ValueError(f"Expected 32-byte Ed25519 secret key, got {len(key_bytes)} bytes")
            self._priv_key = Ed25519PrivateKey.from_private_bytes(key_bytes)
        except Exception as exc:
            raise LiveTradingError(f"Invalid Rota Orderly Ed25519 secret key: {exc}") from exc

    def _sign_headers(self, method: str, path_with_query: str, body_str: str = "") -> Dict[str, str]:
        ts = str(int(time.time() * 1000))
        msg = f"{ts}{method.upper()}{path_with_query}{body_str}"
        sig = self._priv_key.sign(msg.encode("utf-8"))
        b64url_sig = base64.urlsafe_b64encode(sig).decode("ascii")
        return {
            "Content-Type": "application/json" if body_str else "application/x-www-form-urlencoded",
            "orderly-account-id": self.orderly_account_id,
            "orderly-key": self.orderly_key,
            "orderly-signature": b64url_sig,
            "orderly-timestamp": ts,
        }

    def _signed_request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        m = str(method or "GET").upper()
        clean_path = path if path.startswith("/") else f"/{path}"
        qs = urlencode(sorted((str(k), str(v)) for k, v in (params or {}).items() if v is not None))
        path_with_query = f"{clean_path}?{qs}" if qs else clean_path
        body_str = self._json_dumps(json_body) if json_body is not None else ""
        headers = self._sign_headers(m, path_with_query, body_str)
        code, data, text = self._request(
            m,
            path_with_query,
            data=body_str if body_str else None,
            headers=headers,
        )
        if code >= 400:
            raise LiveTradingError(f"Rota/Orderly HTTP {code}: {text[:500]}")
        if isinstance(data, dict) and data.get("success") is False:
            raise LiveTradingError(f"Rota/Orderly error {data.get('code')}: {data.get('message') or data}")
        return data if isinstance(data, dict) else {"raw": data}

    def _symbol_rules(self, orderly_sym: str) -> Dict[str, Any]:
        now = time.monotonic()
        with self._info_lock:
            cached = self._info_cache.get(self.base_url)
            if cached and now - cached[0] < 300.0 and orderly_sym in cached[1]:
                return cached[1][orderly_sym]
        code, payload, _text = self._request("GET", "/v1/public/info")
        if code == 200 and isinstance(payload, dict):
            rows = (payload.get("data") or {}).get("rows") or []
            table = {str(item.get("symbol") or "").upper(): item for item in rows if isinstance(item, dict)}
            with self._info_lock:
                self._info_cache[self.base_url] = (now, table)
            return table.get(orderly_sym, {})
        return {}

    def _format_qty(self, orderly_sym: str, qty: float) -> float:
        rules = self._symbol_rules(orderly_sym)
        tick = rules.get("base_tick") or 0.0001
        floored = floor_decimal_to_step(Decimal(str(qty or 0)), Decimal(str(tick)))
        return float(format_decimal(floored) or 0)

    def _format_price(self, orderly_sym: str, price: float) -> float:
        rules = self._symbol_rules(orderly_sym)
        tick = rules.get("quote_tick") or 0.01
        floored = floor_decimal_to_step(Decimal(str(price or 0)), Decimal(str(tick)))
        return float(format_decimal(floored) or 0)

    def get_account(self) -> Dict[str, Any]:
        return self._signed_request("GET", "/v1/client/info")

    def get_balance(self) -> Dict[str, Any]:
        return self._signed_request("GET", "/v1/client/holding")

    def get_positions(self) -> List[Dict[str, Any]]:
        resp = self._signed_request("GET", "/v1/positions")
        rows = (resp.get("data") or {}).get("rows") or []
        return rows if isinstance(rows, list) else []

    def get_open_orders(self, symbol: str = "") -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"status": "INCOMPLETE"}
        if symbol:
            params["symbol"] = _to_orderly_symbol(symbol)
        resp = self._signed_request("GET", "/v1/orders", params=params)
        rows = (resp.get("data") or {}).get("rows") or []
        return rows if isinstance(rows, list) else []

    def get_ticker(self, symbol: str) -> Dict[str, Any]:
        sym = _to_orderly_symbol(symbol)
        code, payload, text = self._request("GET", f"/v1/public/futures/{sym}")
        if code >= 400 or not isinstance(payload, dict):
            raise LiveTradingError(f"Rota/Orderly ticker HTTP {code}: {text[:300]}")
        row = payload.get("data") or {}
        last = float(row.get("mark_price") or row.get("24h_close") or row.get("index_price") or 0.0)
        return {"symbol": symbol, "last": last, "close": last, "raw": row}

    def set_leverage(self, *, symbol: str, leverage: int) -> Dict[str, Any]:
        return self._signed_request(
            "POST",
            "/v1/client/leverage",
            json_body={"leverage": max(1, int(leverage or 1))},
        )

    def place_market_order(
        self,
        *,
        symbol: str,
        side: str,
        quantity: float,
        reduce_only: bool = False,
        client_order_id: Optional[str] = None,
    ) -> LiveOrderResult:
        sym = _to_orderly_symbol(symbol)
        qty = self._format_qty(sym, quantity)
        if qty <= 0:
            raise LiveTradingError("Invalid Rota/Orderly order quantity")
        body: Dict[str, Any] = {
            "symbol": sym,
            "order_type": "MARKET",
            "order_quantity": qty,
            "side": "BUY" if str(side).lower() == "buy" else "SELL",
        }
        if reduce_only:
            body["reduce_only"] = True
        if client_order_id:
            body["client_order_id"] = str(client_order_id)[:36]
        raw = self._signed_request("POST", "/v1/order", json_body=body)
        data = raw.get("data") if isinstance(raw, dict) else {}
        return LiveOrderResult(
            exchange_id="rota",
            exchange_order_id=str((data or {}).get("order_id") or ""),
            filled=0.0,
            avg_price=0.0,
            raw=raw,
        )

    def place_limit_order(
        self,
        *,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        reduce_only: bool = False,
        client_order_id: Optional[str] = None,
    ) -> LiveOrderResult:
        sym = _to_orderly_symbol(symbol)
        qty = self._format_qty(sym, quantity)
        px = self._format_price(sym, price)
        if qty <= 0 or px <= 0:
            raise LiveTradingError("Invalid Rota/Orderly limit quantity/price")
        body: Dict[str, Any] = {
            "symbol": sym,
            "order_type": "LIMIT",
            "order_quantity": qty,
            "order_price": px,
            "side": "BUY" if str(side).lower() == "buy" else "SELL",
        }
        if reduce_only:
            body["reduce_only"] = True
        if client_order_id:
            body["client_order_id"] = str(client_order_id)[:36]
        raw = self._signed_request("POST", "/v1/order", json_body=body)
        data = raw.get("data") if isinstance(raw, dict) else {}
        return LiveOrderResult(
            exchange_id="rota",
            exchange_order_id=str((data or {}).get("order_id") or ""),
            filled=0.0,
            avg_price=0.0,
            raw=raw,
        )

    def cancel_order(self, *, symbol: str, order_id: str = "") -> Dict[str, Any]:
        if not order_id:
            raise LiveTradingError("Rota/Orderly cancel_order requires order_id")
        return self._signed_request(
            "DELETE",
            "/v1/order",
            params={"symbol": _to_orderly_symbol(symbol), "order_id": str(order_id)},
        )
