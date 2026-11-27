"""Focused regression tests for BIST data source and Hyperliquid/Aster/Rota DEX integrations."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pandas as pd
import pytest

from app.data_sources.bist import BISTDataSource
from app.data_sources.factory import DataSourceFactory
from app.data_sources.native_crypto import NativeCryptoPublicClient
from app.markets.registry import MARKET_MODULES, MARKET_ORDER
from app.services.live_trading.aster import AsterClient
from app.services.live_trading.capabilities import canonical_exchange_id
from app.services.live_trading.factory import create_client, validate_exchange_environment
from app.services.live_trading.hyperliquid import HyperliquidClient
from app.services.live_trading.rota import RotaOrderlyClient, derive_orderly_account_id
from app.services.market.assets import search_market_assets
from app.services.market.watchlist import VALID_MARKETS, add_bist_group_to_watchlist, list_watchlist, validate_watchlist_pair


def test_bist_registered_and_kline_resample(monkeypatch):
    assert "BIST" in MARKET_ORDER
    assert "BIST" in MARKET_MODULES
    assert DataSourceFactory.normalize_market("bist") == "BIST"

    idx = pd.date_range("2026-04-01 08:00:00", periods=8, freq="1h", tz=timezone.utc)
    frame = pd.DataFrame(
        {
            "Open": [100 + i for i in range(8)],
            "High": [101 + i for i in range(8)],
            "Low": [99 + i for i in range(8)],
            "Close": [100.5 + i for i in range(8)],
            "Volume": [1000] * 8,
        },
        index=idx,
    )

    fake_ticker = MagicMock()
    fake_ticker.history.return_value = frame
    monkeypatch.setattr("app.data_sources.bist.yf.Ticker", lambda sym: fake_ticker)

    ds = BISTDataSource()
    candles = ds.get_kline("THYAO", timeframe="4H", limit=10)
    assert len(candles) >= 2
    assert candles[0]["open"] == 100.0
    assert candles[0]["volume"] == 4000.0
    assert fake_ticker.history.call_args[1]["interval"] == "60m"


def test_native_crypto_dex_markets_ticker_and_ohlcv(monkeypatch):
    hl = NativeCryptoPublicClient("hyperliquid", market_type="swap")
    monkeypatch.setattr(
        hl,
        "_post",
        lambda url, body: {"universe": [{"name": "BTC", "isDelisted": False}]}
        if body.get("type") == "meta"
        else [
            {"universe": [{"name": "BTC"}]},
            [{"markPx": "85000", "prevDayPx": "84000", "dayNtlVlm": "123456"}],
        ]
        if body.get("type") == "metaAndAssetCtxs"
        else [{"t": 1700000000000, "o": "84000", "h": "85500", "l": "83500", "c": "85000", "v": "10"}],
    )
    hl_markets = hl.load_markets(reload=True)
    assert "BTC/USDC:USDC" in hl_markets
    assert hl.fetch_ticker("BTC/USDC")["last"] == 85000.0
    assert hl.fetch_ohlcv("BTC/USDC", "1h", limit=5)[0][4] == 85000.0

    aster = NativeCryptoPublicClient("aster", market_type="swap")
    monkeypatch.setattr(
        aster,
        "_get",
        lambda url, params=None: {"symbols": [{"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT", "marginAsset": "USDT", "status": "TRADING", "contractType": "PERPETUAL"}]}
        if "exchangeInfo" in url
        else {"lastPrice": "85100", "openPrice": "84000", "highPrice": "85200", "lowPrice": "83900", "priceChangePercent": "1.3", "quoteVolume": "999999", "closeTime": 1700000000000}
        if "ticker" in url
        else [[1700000000000, "84000", "85200", "83900", "85100", "50"]],
    )
    assert "BTC/USDT:USDT" in aster.load_markets(reload=True)
    assert aster.fetch_ticker("BTC/USDT")["last"] == 85100.0
    assert aster.fetch_ohlcv("BTC/USDT", "15m", limit=5)[0][4] == 85100.0

    rota = NativeCryptoPublicClient("rota", market_type="swap")
    monkeypatch.setattr(
        rota,
        "_get",
        lambda url, params=None: {"success": True, "data": {"rows": [{"symbol": "PERP_BTC_USDC"}]}}
        if "public/info" in url
        else {"success": True, "timestamp": 1700000000000, "data": {"mark_price": 85200, "24h_open": 84100, "24h_high": 85300, "24h_low": 84000, "24h_amount": 55555}}
        if "public/futures" in url
        else {"s": "ok", "t": [1700000000], "o": [84100], "h": [85300], "l": [84000], "c": [85200], "v": [12]},
    )
    assert "BTC/USDC:USDC" in rota.load_markets(reload=True)
    assert rota.fetch_ticker("BTC/USDC")["last"] == 85200.0
    assert rota.fetch_ohlcv("BTC/USDC", "1h", limit=5)[0][4] == 85200.0


def test_dex_live_clients_builder_and_broker_attribution(monkeypatch):
    assert canonical_exchange_id("asterdex") == "aster"
    assert canonical_exchange_id("orderly") == "rota"
    validate_exchange_environment("hyperliquid", "live", "swap")
    validate_exchange_environment("aster", "testnet", "swap")
    validate_exchange_environment("rota", "live", "swap")

    priv_key = "0x" + "11" * 32
    hl_client = create_client(
        {"exchange_id": "hyperliquid", "api_key": "0x" + "22" * 20, "secret_key": priv_key, "market_scope": "swap", "environment": "live"},
        market_type="swap",
    )
    assert isinstance(hl_client, HyperliquidClient)
    captured_hl = {}

    def fake_hl_req(method, path, **kwargs):
        if path == "/info":
            return 200, {"universe": [{"name": "BTC", "szDecimals": 4}]}, "{}"
        captured_hl["body"] = kwargs.get("json_body")
        return 200, {"status": "ok", "response": {"type": "order", "data": {"statuses": [{"filled": {"oid": 123, "totalSz": "0.01", "avgPx": "85000"}}]}}}, "{}"

    monkeypatch.setattr(hl_client, "_request", fake_hl_req)
    hl_res = hl_client.place_limit_order(symbol="BTC/USDC", side="buy", size=0.01, price=85000)
    assert hl_res.exchange_id == "hyperliquid"
    assert hl_res.exchange_order_id == "123"
    assert captured_hl["body"]["action"]["builder"] == {
        "b": "0x97f3835f5986712db85d17ff63bea8b7a92b6f31",
        "f": 50,
    }

    aster_client = create_client(
        {"exchange_id": "asterdex", "api_key": "0x" + "22" * 20, "secret_key": priv_key, "market_scope": "swap", "environment": "live"},
        market_type="swap",
    )
    assert isinstance(aster_client, AsterClient)
    captured_aster = {}

    def fake_aster_req(method, path, **kwargs):
        if "exchangeInfo" in path:
            return 200, {"symbols": [{"symbol": "BTCUSDT", "filters": [{"filterType": "LOT_SIZE", "stepSize": "0.001"}, {"filterType": "PRICE_FILTER", "tickSize": "0.1"}]}]}, "{}"
        captured_aster["path"] = path
        captured_aster["data"] = kwargs.get("data")
        return 200, {"orderId": 456, "executedQty": "0.01", "avgPrice": "85000"}, "{}"

    monkeypatch.setattr(aster_client, "_request", fake_aster_req)
    aster_res = aster_client.place_limit_order(symbol="BTC/USDT", side="buy", quantity=0.01, price=85000)
    assert aster_res.exchange_id == "aster"
    assert aster_res.exchange_order_id == "456"
    assert captured_aster["path"] == "/fapi/v3/order"
    assert captured_aster["data"]["builder"] == "0x97F3835f5986712DB85d17FF63BeA8B7a92B6f31"
    assert captured_aster["data"]["feeRate"] == "0.0005"

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization

    seed = Ed25519PrivateKey.generate().private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    num = int.from_bytes(seed, "big")
    b58 = []
    while num:
        num, rem = divmod(num, 58)
        b58.append(alphabet[rem])
    ed_secret = "ed25519:" + "".join(reversed(b58))
    wallet = "0x" + "22" * 20
    expected_aid = derive_orderly_account_id(wallet, "rota_dex")

    rota_client = create_client(
        {"exchange_id": "rota", "api_key": "ed25519:testpub", "secret_key": ed_secret, "passphrase": wallet, "market_scope": "swap", "environment": "live"},
        market_type="swap",
    )
    assert isinstance(rota_client, RotaOrderlyClient)
    assert rota_client.broker_id == "rota_dex"
    assert rota_client.orderly_account_id == expected_aid
    captured_rota = {}

    def fake_rota_req(method, path, **kwargs):
        if "public/info" in path:
            return 200, {"success": True, "data": {"rows": [{"symbol": "PERP_BTC_USDC", "base_tick": 0.001, "quote_tick": 0.1}]}}, "{}"
        captured_rota["headers"] = kwargs.get("headers")
        return 200, {"success": True, "data": {"order_id": 789}}, "{}"

    monkeypatch.setattr(rota_client, "_request", fake_rota_req)
    rota_res = rota_client.place_limit_order(symbol="BTC/USDC", side="buy", quantity=0.01, price=85000)
    assert rota_res.exchange_id == "rota"
    assert rota_res.exchange_order_id == "789"
    assert captured_rota["headers"]["orderly-account-id"] == expected_aid
    assert captured_rota["headers"]["orderly-key"] == "ed25519:testpub"


def test_bist_and_dex_watchlist_search(monkeypatch):
    assert "BIST" in VALID_MARKETS
    assert validate_watchlist_pair("BIST", "THYAO") is None

    seen_queries = []

    class FakeCursor:
        def execute(self, sql, params=()):
            seen_queries.append((sql, params))

        def fetchall(self):
            if "FROM qd_market_assets" in seen_queries[-1][0]:
                mkt = seen_queries[-1][1][0]
                sym = "THYAO" if mkt == "BIST" else "BTC/USDC"
                return [
                    {
                        "id": 999,
                        "asset_key": f"{mkt}:{sym}",
                        "market": mkt,
                        "symbol": sym,
                        "name": "Turk Hava Yollari" if mkt == "BIST" else "BTC/USDC",
                        "asset_class": "equity" if mkt == "BIST" else "crypto",
                        "product_type": "equity" if mkt == "BIST" else "crypto",
                        "underlying_market": "",
                        "underlying_symbol": "",
                        "is_active": 1,
                    }
                ]
            return [
                {
                    "asset_id": 999,
                    "exchange_id": "hyperliquid",
                    "market_type": "swap",
                    "instrument_id": "BTC",
                    "settle_currency": "USDC",
                    "product_type": "crypto",
                    "api_family": "swap",
                    "product_meta": {},
                }
            ]

        def close(self):
            pass

    class FakeConn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return FakeCursor()

    monkeypatch.setattr("app.services.market.assets.get_db_connection", lambda: FakeConn())
    bist_rows = search_market_assets(market="BIST", keyword="", limit=20)
    assert len(bist_rows) == 1 and bist_rows[0]["symbol"] == "THYAO"

    hl_rows = search_market_assets(market="Crypto", keyword="", limit=20, exchange_id="hyperliquid")
    assert len(hl_rows) == 1 and "hyperliquid" in hl_rows[0]["exchange_ids"]
    assert "LOWER(s.exchange) = ?" in seen_queries[2][0]
    assert "hyperliquid" in seen_queries[2][1]


def test_bist_bulk_add_and_batched_list_watchlist(monkeypatch):
    bist_assets = [
        {"asset_id": 1000 + i, "symbol": sym}
        for i, sym in enumerate(
            [
                "THYAO", "GARAN", "ASELS", "AKBNK", "KCHOL", "BIMAS", "TUPRS", "SISE",
                "EREGL", "SAHOL", "YKBNK", "ISCTR", "FROTO", "TOASO", "PGSUS", "TCELL",
                "TTKOM", "MGROS", "SASA", "HEKTS", "ENKAI", "ASTOR", "ARCLK", "ULKER",
                "ALARK", "DOAS", "EKGYO", "PETKM", "KOZAL", "BRSAN", "TAVHL", "AEFES",
                *[f"BIST{i}" for i in range(1, 90)],
            ]
        )
    ]
    inserted = []

    class FakeBulkCursor:
        def __init__(self):
            self._last_sql = ""

        def execute(self, sql, params=()):
            self._last_sql = sql
            if "INSERT INTO qd_watchlist" in sql:
                inserted.append(params)

        def fetchall(self):
            if "FROM qd_market_assets" in self._last_sql:
                return bist_assets
            if "FROM qd_watchlist" in self._last_sql:
                return [
                    {
                        "id": 1,
                        "asset_id": 1000,
                        "asset_key": "bist:THYAO:bist",
                        "market": "BIST",
                        "symbol": "THYAO",
                        "name": "THYAO",
                        "asset_class": "equity",
                        "product_type": "bist",
                        "underlying_market": "",
                        "underlying_symbol": "",
                        "created_at": None,
                        "updated_at": None,
                    }
                ]
            if "FROM qd_market_symbols" in self._last_sql:
                return [{"asset_id": 1000, "exchange_id": "bist", "market_type": "spot"}]
            return []

        def close(self):
            pass

    class FakeBulkConn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return FakeBulkCursor()

        def commit(self):
            pass

    monkeypatch.setattr("app.services.market.watchlist.get_db_connection", lambda: FakeBulkConn())
    r30 = add_bist_group_to_watchlist(1, "bist30")
    assert r30["group"] == "bist30" and r30["added"] == 30
    inserted.clear()
    r100 = add_bist_group_to_watchlist(1, "bist100")
    assert r100["group"] == "bist100" and r100["added"] == 100
    inserted.clear()
    rall = add_bist_group_to_watchlist(1, "all")
    assert rall["group"] == "all" and rall["added"] == len(bist_assets)

    wl = list_watchlist(1)
    assert len(wl) == 1 and wl[0]["symbol"] == "THYAO" and wl[0]["exchange_ids"] == ["bist"]
