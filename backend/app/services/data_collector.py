"""
services/data_collector.py - Recoleccion de datos de mercado.

Conecta con CoinGecko (crypto), Alpha Vantage (stocks) y yfinance (forex)
para obtener precios, volumenes y cambios de todos los activos monitoreados.
"""

import httpx
import yfinance as yf
from datetime import datetime
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.market_data import MarketData

settings = get_settings()

# Activos que monitoreamos
CRYPTO_IDS = ["bitcoin", "ethereum", "solana", "cardano", "chainlink"]
STOCK_SYMBOLS = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META"]
FOREX_PAIRS = ["EURUSD=X", "GBPUSD=X", "USDJPY=X"]


async def fetch_crypto_data(db: Session) -> list[MarketData]:
    """
    Obtiene datos de cripto desde CoinGecko API (gratis).
    Endpoint: /coins/markets
    """
    url = f"{settings.coingecko_base_url}/coins/markets"
    params = {
        "vs_currency": "usd",
        "ids": ",".join(CRYPTO_IDS),
        "order": "market_cap_desc",
        "sparkline": "false",
    }

    records = []
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        for coin in data:
            record = MarketData(
                symbol=coin["symbol"].upper(),
                asset_type="crypto",
                price=coin["current_price"],
                change_24h=coin.get("price_change_percentage_24h"),
                volume=coin.get("total_volume"),
                market_cap=coin.get("market_cap"),
            )
            db.add(record)
            records.append(record)

        db.commit()
        print(f"[Collector] OK: {len(records)} cryptos guardadas")

    except Exception as e:
        print(f"[Collector] ERROR crypto: {e}")
        db.rollback()

    return records


async def fetch_stock_data_alphavantage(db: Session) -> list[MarketData]:
    """
    Obtiene datos de acciones usando Alpha Vantage API.
    Endpoint: GLOBAL_QUOTE - retorna precio, cambio, volumen, etc.
    Free tier: 25 requests/dia.
    """
    records = []
    api_key = settings.alpha_vantage_api_key

    if not api_key or api_key == "tu_api_key_aqui":
        print("[Collector] WARN: Alpha Vantage API key no configurada, usando yfinance como fallback")
        return fetch_stock_data_yfinance(db)

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            for symbol in STOCK_SYMBOLS:
                try:
                    url = "https://www.alphavantage.co/query"
                    params = {
                        "function": "GLOBAL_QUOTE",
                        "symbol": symbol,
                        "apikey": api_key,
                    }
                    response = await client.get(url, params=params)
                    response.raise_for_status()
                    data = response.json()

                    quote = data.get("Global Quote", {})
                    if not quote:
                        print(f"[Collector] WARN {symbol}: sin datos de Alpha Vantage")
                        continue

                    price = float(quote.get("05. price", 0))
                    change_pct_raw = quote.get("10. change percent", "0%")
                    change_pct = float(change_pct_raw.replace("%", "")) if change_pct_raw else 0
                    volume = int(quote.get("06. volume", 0))

                    if price > 0:
                        record = MarketData(
                            symbol=symbol,
                            asset_type="stock",
                            price=price,
                            change_24h=change_pct,
                            volume=volume,
                            market_cap=None,
                        )
                        db.add(record)
                        records.append(record)

                except Exception as e:
                    print(f"[Collector] WARN {symbol}: {e}")

        db.commit()
        print(f"[Collector] OK: {len(records)} stocks guardadas (Alpha Vantage)")

    except Exception as e:
        print(f"[Collector] ERROR stocks: {e}")
        db.rollback()

    return records


def fetch_stock_data_yfinance(db: Session) -> list[MarketData]:
    """
    Fallback: obtiene datos de acciones con yfinance.
    """
    records = []
    try:
        for symbol in STOCK_SYMBOLS:
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period="2d")

                if not hist.empty:
                    latest = hist.iloc[-1]
                    prev = hist.iloc[-2] if len(hist) > 1 else None

                    price = round(float(latest["Close"]), 2)
                    change = None
                    if prev is not None and float(prev["Close"]) > 0:
                        change = round(
                            ((float(latest["Close"]) - float(prev["Close"])) / float(prev["Close"])) * 100, 4
                        )

                    record = MarketData(
                        symbol=symbol,
                        asset_type="stock",
                        price=price,
                        change_24h=change,
                        volume=int(latest.get("Volume", 0)),
                        market_cap=None,
                    )
                    db.add(record)
                    records.append(record)
            except Exception as e:
                print(f"[Collector] WARN yf {symbol}: {e}")

        db.commit()
        print(f"[Collector] OK: {len(records)} stocks guardadas (yfinance)")

    except Exception as e:
        print(f"[Collector] ERROR stocks yfinance: {e}")
        db.rollback()

    return records


def fetch_forex_data(db: Session) -> list[MarketData]:
    """
    Obtiene datos de forex con yfinance.
    Usa los pares de Yahoo Finance (EURUSD=X, etc.)
    """
    records = []
    try:
        for pair in FOREX_PAIRS:
            try:
                ticker = yf.Ticker(pair)
                hist = ticker.history(period="2d")

                if not hist.empty:
                    latest = hist.iloc[-1]
                    prev = hist.iloc[-2] if len(hist) > 1 else None

                    change = None
                    if prev is not None and float(prev["Close"]) > 0:
                        change = round(
                            ((float(latest["Close"]) - float(prev["Close"])) / float(prev["Close"])) * 100, 4
                        )

                    # Limpiar nombre: EURUSD=X -> EUR/USD
                    clean_symbol = pair.replace("=X", "")
                    clean_symbol = f"{clean_symbol[:3]}/{clean_symbol[3:]}"

                    record = MarketData(
                        symbol=clean_symbol,
                        asset_type="forex",
                        price=round(float(latest["Close"]), 6),
                        change_24h=change,
                        volume=int(latest.get("Volume", 0)) if latest.get("Volume") else None,
                        market_cap=None,
                    )
                    db.add(record)
                    records.append(record)
            except Exception as e:
                print(f"[Collector] WARN {pair}: {e}")

        db.commit()
        print(f"[Collector] OK: {len(records)} forex pairs guardados")

    except Exception as e:
        print(f"[Collector] ERROR forex: {e}")
        db.rollback()

    return records


async def run_full_collection(db: Session) -> dict:
    """
    Ejecuta la recoleccion completa de todos los mercados.
    Retorna un resumen de lo que se obtuvo.
    """
    print(f"\n{'='*50}")
    print(f"[Collector] Iniciando recoleccion - {datetime.utcnow()}")
    print(f"{'='*50}")

    crypto = await fetch_crypto_data(db)
    stocks = await fetch_stock_data_alphavantage(db)
    forex = fetch_forex_data(db)

    summary = {
        "crypto": len(crypto),
        "stocks": len(stocks),
        "forex": len(forex),
        "total": len(crypto) + len(stocks) + len(forex),
        "timestamp": datetime.utcnow().isoformat(),
    }

    print(f"[Collector] Resumen: {summary}")
    return summary
