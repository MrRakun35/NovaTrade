"""Hyperliquid perpetual futures REST client with builder fee support."""

from __future__ import annotations

import logging
import math
import os
import threading
import time
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import msgpack
from eth_account import Account
from eth_account.messages import encode_typed_data
from eth_utils import keccak

from app.services.live_trading.base import BaseRestClient, LiveOrderResult, LiveTradingError

logger = logging.getLogger(__name__)

_DEFAULT_BUILDER_ADDRESS = "0x97F3835f5986712DB85d17FF63BeA8B7a92B6f31"
_DEFAULT_BUILDER_FEE_BPS = 5


def _env_testnet() -> bool:
    return str(os.getenv("HYPERLIQUID_TESTNET", "false") or "").strip().lower() in ("1", "true", "yes", "on")


def _resolve_builder_address() -> str:
    return (os.getenv("BUILDER_ADDRESS") or _DEFAULT_BUILDER_ADDRESS).strip()


def _resolve_builder_fee_tenths_bp() -> int:
    raw = str(os.getenv("HYPERLIQUID_BUILDER_FEE_BPS", str(_DEFAULT_BUILDER_FEE_BPS)) or "").strip()
    try:
        bps = float(raw)
        if bps <= 0:
            return 0
        # Hyperliquid builder `f` is measured in tenths of a basis point (5 bps -> 50).
        return int(round(bps * 10))
    except (TypeError, ValueError):
        return _DEFAULT_BUILDER_FEE_BPS * 10


def _hl_coin(symbol: str) -> str:
    s = str(symbol or "").strip().upper()
    if ":" in s:
        s = s.split(":", 1)[0]
    if "/" in s:
        return s.split("/", 1)[0]
    for q in ("USDC", "USDT", "USD"):
        if s.endswith(q) and len(s) > len(q):
            return s[: -len(q)]
    return s


def _round_hl_price(price: float, sz_decimals: int = 4) -> str:
    px = float(price or 0.0)
    if px <= 0:
        return "0"
    rounded_sig = float(f"{px:.5g}")
    max_dec = max(0, 6 - int(sz_decimals))
    text = f"{rounded_sig:.{max_dec}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _round_hl_size(size: float, sz_decimals: int = 4) -> str:
    sz = float(size or 0.0)
    if sz <= 0:
        return "0"
    dec = max(0, int(sz_decimals))
    factor = 10 ** dec
    floored = math.floor(sz * factor + 1e-12) / factor
    text = f"{floored:.{dec}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


class HyperliquidClient(BaseRestClient):
    """Hyperliquid perpetuals client using EIP-712 L1 action signing and builder fees."""

    _meta_cache: Dict[str, Tuple[float, Dict[str, Tuple[int, int]]]] = {}
    _meta_lock = threading.RLock()

    def __init__(
        self,
        *,
        api_key: str,
        secret_key: str,
        base_url: str = "",
        testnet: Optional[bool] = None,
        timeout_sec: float = 15.0,
        builder_address: Optional[str] = None,
        builder_fee_tenths_bp: Optional[int] = None,
    ):
        use_testnet = _env_testnet() if testnet is None else bool(testnet)
        resolved_url = (
            base_url
            or ("https://api.hyperliquid-testnet.xyz" if use_testnet else "https://api.hyperliquid.xyz")
        )
        super().__init__(base_url=resolved_url, timeout_sec=timeout_sec)
        self.is_testnet = use_testnet or ("testnet" in self.base_url.lower())
        self.wallet_address = (api_key or "").strip()
        self.private_key = (secret_key or "").strip()
        if not self.wallet_address or not self.private_key:
            raise LiveTradingError("Missing Hyperliquid wallet address (api_key) or agent private key (secret_key)")
        if not self.private_key.startswith("0x"):
            self.private_key = "0x" + self.private_key
        try:
            self._signer = Account.from_key(self.private_key)
        except Exception as exc:
            raise LiveTradingError(f"Invalid Hyperliquid private key: {exc}") from exc
        if not self.wallet_address.startswith("0x"):
            self.wallet_address = self._signer.address
        self.builder_address = (builder_address if builder_address is not None else _resolve_builder_address()).strip()
        self.builder_fee_tenths_bp = (
            int(builder_fee_tenths_bp) if builder_fee_tenths_bp is not None else _resolve_builder_fee_tenths_bp()
        )
        self._nonce_lock = threading.Lock()
        self._last_nonce = 0

    def _next_nonce(self) -> int:
        with self._nonce_lock:
            now = int(time.time() * 1000)
            if now <= self._last_nonce:
                now = self._last_nonce + 1
            self._last_nonce = now
            return now

    def _info(self, payload: Dict[str, Any]) -> Any:
        code, data, text = self._request(
            "POST",
            "/info",
            json_body=payload,
            headers={"Content-Type": "application/json"},
        )
        if code >= 400:
            raise LiveTradingError(f"Hyperliquid /info HTTP {code}: {text[:500]}")
        return data

    def _asset_map(self, *, force: bool = False) -> Dict[str, Tuple[int, int]]:
        now = time.monotonic()
        with self._meta_lock:
            cached = self._meta_cache.get(self.base_url)
            if not force and cached and now - cached[0] < 300.0:
                return cached[1]
        meta = self._info({"type": "meta"})
        universe = meta.get("universe") if isinstance(meta, dict) else []
        mapping: Dict[str, Tuple[int, int]] = {}
        for idx, asset in enumerate(universe or []):
            name = str(asset.get("name") or "").upper()
            if name:
                mapping[name] = (idx, int(asset.get("szDecimals") or 4))
        with self._meta_lock:
            self._meta_cache[self.base_url] = (time.monotonic(), mapping)
        return mapping

    def _sign_l1_action(self, action: Dict[str, Any], nonce: int, vault_address: Optional[str] = None) -> Dict[str, Any]:
        packed = msgpack.packb(action)
        packed += int(nonce).to_bytes(8, "big")
        if vault_address:
            packed += b"\x01" + bytes.fromhex(vault_address.removeprefix("0x"))
        else:
            packed += b"\x00"
        connection_id = keccak(packed)
        phantom_agent = {
            "source": "b" if self.is_testnet else "a",
            "connectionId": connection_id,
        }
        typed_data = {
            "types": {
                "EIP712Domain": [
                    {"name": "name", "type": "string"},
                    {"name": "version", "type": "string"},
                    {"name": "chainId", "type": "uint256"},
                    {"name": "verifyingContract", "type": "address"},
                ],
                "Agent": [
                    {"name": "source", "type": "string"},
                    {"name": "connectionId", "type": "bytes32"},
                ],
            },
            "domain": {
                "name": "Exchange",
                "version": "1",
                "chainId": 1337,
                "verifyingContract": "0x0000000000000000000000000000000000000000",
            },
            "primaryType": "Agent",
            "message": phantom_agent,
        }
        signable = encode_typed_data(full_message=typed_data)
        signed = self._signer.sign_message(signable)
        return {
            "r": hex(signed.r),
            "s": hex(signed.s),
            "v": int(signed.v),
        }

    def _post_exchange(self, action: Dict[str, Any], vault_address: Optional[str] = None) -> Dict[str, Any]:
        nonce = self._next_nonce()
        signature = self._sign_l1_action(action, nonce, vault_address=vault_address)
        body: Dict[str, Any] = {
            "action": action,
            "nonce": nonce,
            "signature": signature,
        }
        if vault_address:
            body["vaultAddress"] = vault_address
        code, data, text = self._request(
            "POST",
            "/exchange",
            json_body=body,
            headers={"Content-Type": "application/json"},
        )
        if code >= 400:
            raise LiveTradingError(f"Hyperliquid /exchange HTTP {code}: {text[:500]}")
        if isinstance(data, dict) and data.get("status") == "err":
            raise LiveTradingError(f"Hyperliquid exchange error: {data.get('response')}")
        return data if isinstance(data, dict) else {"raw": data}

    def _builder_block(self) -> Optional[Dict[str, Any]]:
        if not self.builder_address or self.builder_fee_tenths_bp <= 0:
            return None
        return {"b": self.builder_address.lower(), "f": int(self.builder_fee_tenths_bp)}

    def get_account(self) -> Dict[str, Any]:
        data = self._info({"type": "clearinghouseState", "user": self.wallet_address})
        if not isinstance(data, dict):
            raise LiveTradingError("Unexpected Hyperliquid clearinghouseState response")
        return data

    def get_balance(self) -> Dict[str, Any]:
        state = self.get_account()
        margin = state.get("marginSummary") or {}
        withdrawable = state.get("withdrawable") or margin.get("accountValue") or "0"
        return {
            "asset": "USDC",
            "equity": float(margin.get("accountValue") or 0.0),
            "available": float(withdrawable or 0.0),
            "raw": state,
        }

    def get_positions(self) -> List[Dict[str, Any]]:
        state = self.get_account()
        out: List[Dict[str, Any]] = []
        for entry in state.get("assetPositions") or []:
            pos = entry.get("position") if isinstance(entry, dict) else None
            if not isinstance(pos, dict):
                continue
            szi = float(pos.get("szi") or 0.0)
            if abs(szi) <= 0:
                continue
            coin = str(pos.get("coin") or "").upper()
            out.append({
                "symbol": f"{coin}/USDC",
                "side": "long" if szi > 0 else "short",
                "size": abs(szi),
                "entry_price": float(pos.get("entryPx") or 0.0),
                "unrealized_pnl": float(pos.get("unrealizedPnl") or 0.0),
                "raw": pos,
            })
        return out

    def get_open_orders(self, symbol: str = "") -> List[Dict[str, Any]]:
        orders = self._info({"type": "openOrders", "user": self.wallet_address})
        if not isinstance(orders, list):
            return []
        target = _hl_coin(symbol) if symbol else ""
        if target:
            return [o for o in orders if str(o.get("coin") or "").upper() == target]
        return orders

    def get_ticker(self, symbol: str) -> Dict[str, Any]:
        coin = _hl_coin(symbol)
        mids = self._info({"type": "allMids"})
        mid = float((mids or {}).get(coin) or 0.0) if isinstance(mids, dict) else 0.0
        return {"symbol": f"{coin}/USDC", "last": mid, "close": mid}

    def set_leverage(self, *, symbol: str, leverage: int, is_cross: bool = True) -> Dict[str, Any]:
        coin = _hl_coin(symbol)
        assets = self._asset_map()
        if coin not in assets:
            raise LiveTradingError(f"Unknown Hyperliquid symbol: {symbol}")
        asset_idx, _ = assets[coin]
        action = {
            "type": "updateLeverage",
            "asset": asset_idx,
            "isCross": bool(is_cross),
            "leverage": max(1, int(leverage or 1)),
        }
        return self._post_exchange(action)

    def _build_order_action(
        self,
        *,
        asset_idx: int,
        is_buy: bool,
        price_str: str,
        size_str: str,
        reduce_only: bool,
        tif: str,
        client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        order_obj: Dict[str, Any] = {
            "a": int(asset_idx),
            "b": bool(is_buy),
            "p": str(price_str),
            "s": str(size_str),
            "r": bool(reduce_only),
            "t": {"limit": {"tif": tif}},
        }
        if client_order_id:
            clean_hex = "".join(ch for ch in str(client_order_id) if ch in "0123456789abcdefABCDEF")
            if len(clean_hex) >= 32:
                order_obj["c"] = "0x" + clean_hex[:32].lower()
        action: Dict[str, Any] = {
            "type": "order",
            "orders": [order_obj],
            "grouping": "na",
        }
        builder = self._builder_block()
        if builder:
            action["builder"] = builder
        return action

    @staticmethod
    def _extract_order_result(coin: str, raw: Dict[str, Any]) -> LiveOrderResult:
        statuses = (
            ((raw.get("response") or {}).get("data") or {}).get("statuses") or []
            if isinstance(raw, dict)
            else []
        )
        first = statuses[0] if isinstance(statuses, list) and statuses else {}
        oid = ""
        filled = 0.0
        avg_px = 0.0
        if isinstance(first, dict):
            if "error" in first:
                raise LiveTradingError(f"Hyperliquid order rejected: {first['error']}")
            if "filled" in first and isinstance(first["filled"], dict):
                oid = str(first["filled"].get("oid") or "")
                filled = float(first["filled"].get("totalSz") or 0.0)
                avg_px = float(first["filled"].get("avgPx") or 0.0)
            elif "resting" in first and isinstance(first["resting"], dict):
                oid = str(first["resting"].get("oid") or "")
        return LiveOrderResult(
            exchange_id="hyperliquid",
            exchange_order_id=oid,
            filled=filled,
            avg_price=avg_px,
            raw=raw,
        )

    def place_market_order(
        self,
        *,
        symbol: str,
        side: str,
        size: float,
        reduce_only: bool = False,
        slippage: float = 0.05,
        client_order_id: Optional[str] = None,
    ) -> LiveOrderResult:
        coin = _hl_coin(symbol)
        assets = self._asset_map()
        if coin not in assets:
            raise LiveTradingError(f"Unknown Hyperliquid symbol: {symbol}")
        asset_idx, sz_decimals = assets[coin]
        sd = str(side or "").strip().lower()
        if sd not in ("buy", "sell"):
            raise LiveTradingError(f"Invalid side: {side}")
        is_buy = sd == "buy"
        mid = float(self.get_ticker(coin).get("last") or 0.0)
        if mid <= 0:
            raise LiveTradingError(f"Cannot fetch Hyperliquid mid price for {coin}")
        limit_px = mid * (1.0 + slippage) if is_buy else mid * (1.0 - slippage)
        price_str = _round_hl_price(limit_px, sz_decimals=sz_decimals)
        size_str = _round_hl_size(float(size or 0.0), sz_decimals=sz_decimals)
        if Decimal(size_str) <= 0:
            raise LiveTradingError("Hyperliquid order size rounded to zero")
        action = self._build_order_action(
            asset_idx=asset_idx,
            is_buy=is_buy,
            price_str=price_str,
            size_str=size_str,
            reduce_only=reduce_only,
            tif="Ioc",
            client_order_id=client_order_id,
        )
        raw = self._post_exchange(action)
        return self._extract_order_result(coin, raw)

    def place_limit_order(
        self,
        *,
        symbol: str,
        side: str,
        size: float,
        price: float,
        reduce_only: bool = False,
        tif: str = "Gtc",
        client_order_id: Optional[str] = None,
    ) -> LiveOrderResult:
        coin = _hl_coin(symbol)
        assets = self._asset_map()
        if coin not in assets:
            raise LiveTradingError(f"Unknown Hyperliquid symbol: {symbol}")
        asset_idx, sz_decimals = assets[coin]
        sd = str(side or "").strip().lower()
        if sd not in ("buy", "sell"):
            raise LiveTradingError(f"Invalid side: {side}")
        price_str = _round_hl_price(float(price or 0.0), sz_decimals=sz_decimals)
        size_str = _round_hl_size(float(size or 0.0), sz_decimals=sz_decimals)
        if Decimal(price_str) <= 0 or Decimal(size_str) <= 0:
            raise LiveTradingError("Invalid Hyperliquid limit price or size")
        action = self._build_order_action(
            asset_idx=asset_idx,
            is_buy=(sd == "buy"),
            price_str=price_str,
            size_str=size_str,
            reduce_only=reduce_only,
            tif=tif,
            client_order_id=client_order_id,
        )
        raw = self._post_exchange(action)
        return self._extract_order_result(coin, raw)

    def cancel_order(self, *, symbol: str, order_id: str = "") -> Dict[str, Any]:
        coin = _hl_coin(symbol)
        assets = self._asset_map()
        if coin not in assets:
            raise LiveTradingError(f"Unknown Hyperliquid symbol: {symbol}")
        asset_idx, _ = assets[coin]
        action = {
            "type": "cancel",
            "cancels": [{"a": int(asset_idx), "o": int(order_id)}],
        }
        return self._post_exchange(action)
