import os
import json
import time
import requests
import yfinance as yf
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

FMP_API_KEY = os.getenv("FMP_API_KEY", "")
FMP_BASE = "https://financialmodelingprep.com/api/v3"
CACHE_FILE = Path(__file__).parent / "cache.json"
CACHE_TTL = 86400  # 24 hours

TICKERS = [
    "AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "BRK-B",
    "JPM", "JNJ", "V", "PG", "UNH", "HD", "MA", "DIS", "ADBE", "CRM",
    "NFLX", "CMCSA", "PFE", "KO", "PEP", "TMO", "ABT", "COST", "AVGO",
    "MRK", "WMT", "CSCO", "ACN", "MCD", "LIN", "DHR", "TXN", "NEE",
    "LOW", "UPS", "PM", "RTX", "HON", "INTC", "AMGN", "IBM", "GS",
    "CAT", "BA", "MMM", "GE", "AXP",
]

TICKER_INFO = {
    "AAPL": ("Apple Inc.", "Technology"),
    "MSFT": ("Microsoft Corp.", "Technology"),
    "AMZN": ("Amazon.com Inc.", "Consumer Cyclical"),
    "GOOGL": ("Alphabet Inc.", "Technology"),
    "META": ("Meta Platforms Inc.", "Technology"),
    "NVDA": ("NVIDIA Corp.", "Technology"),
    "TSLA": ("Tesla Inc.", "Consumer Cyclical"),
    "BRK-B": ("Berkshire Hathaway", "Financial Services"),
    "JPM": ("JPMorgan Chase & Co.", "Financial Services"),
    "JNJ": ("Johnson & Johnson", "Healthcare"),
    "V": ("Visa Inc.", "Financial Services"),
    "PG": ("Procter & Gamble", "Consumer Defensive"),
    "UNH": ("UnitedHealth Group", "Healthcare"),
    "HD": ("The Home Depot", "Consumer Cyclical"),
    "MA": ("Mastercard Inc.", "Financial Services"),
    "DIS": ("The Walt Disney Co.", "Communication Services"),
    "ADBE": ("Adobe Inc.", "Technology"),
    "CRM": ("Salesforce Inc.", "Technology"),
    "NFLX": ("Netflix Inc.", "Communication Services"),
    "CMCSA": ("Comcast Corp.", "Communication Services"),
    "PFE": ("Pfizer Inc.", "Healthcare"),
    "KO": ("The Coca-Cola Co.", "Consumer Defensive"),
    "PEP": ("PepsiCo Inc.", "Consumer Defensive"),
    "TMO": ("Thermo Fisher Scientific", "Healthcare"),
    "ABT": ("Abbott Laboratories", "Healthcare"),
    "COST": ("Costco Wholesale", "Consumer Defensive"),
    "AVGO": ("Broadcom Inc.", "Technology"),
    "MRK": ("Merck & Co.", "Healthcare"),
    "WMT": ("Walmart Inc.", "Consumer Defensive"),
    "CSCO": ("Cisco Systems", "Technology"),
    "ACN": ("Accenture plc", "Technology"),
    "MCD": ("McDonald's Corp.", "Consumer Cyclical"),
    "LIN": ("Linde plc", "Basic Materials"),
    "DHR": ("Danaher Corp.", "Healthcare"),
    "TXN": ("Texas Instruments", "Technology"),
    "NEE": ("NextEra Energy", "Utilities"),
    "LOW": ("Lowe's Companies", "Consumer Cyclical"),
    "UPS": ("United Parcel Service", "Industrials"),
    "PM": ("Philip Morris Int'l", "Consumer Defensive"),
    "RTX": ("RTX Corporation", "Industrials"),
    "HON": ("Honeywell Int'l", "Industrials"),
    "INTC": ("Intel Corp.", "Technology"),
    "AMGN": ("Amgen Inc.", "Healthcare"),
    "IBM": ("IBM Corp.", "Technology"),
    "GS": ("Goldman Sachs Group", "Financial Services"),
    "CAT": ("Caterpillar Inc.", "Industrials"),
    "BA": ("Boeing Co.", "Industrials"),
    "MMM": ("3M Company", "Industrials"),
    "GE": ("General Electric", "Industrials"),
    "AXP": ("American Express", "Financial Services"),
}


def _safe_get(d, *keys, default=None):
    """Safely traverse nested dicts."""
    for k in keys:
        if isinstance(d, dict):
            d = d.get(k, default)
        else:
            return default
    return d


def _fmp_get(endpoint: str, ticker: str, limit: int = 10) -> list | None:
    """Fetch data from FMP API."""
    if not FMP_API_KEY:
        return None
    url = f"{FMP_BASE}/{endpoint}/{ticker}"
    params = {"limit": limit, "apikey": FMP_API_KEY}
    try:
        resp = requests.get(url, params=params, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                return data
            return None
        return None
    except Exception:
        return None


def _fetch_yfinance_data(ticker: str) -> dict:
    """Fetch basic info and financials from yfinance."""
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}

        result = {
            "price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "market_cap": info.get("marketCap"),
            "trailing_pe": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "price_to_book": info.get("priceToBook"),
            "price_to_sales": info.get("priceToSalesTrailing12Months"),
        }

        # Fetch income statement
        try:
            inc = t.financials
            if inc is not None and not inc.empty:
                result["yf_income"] = {
                    str(col.date()): {
                        str(idx): (float(val) if val == val else None)
                        for idx, val in inc[col].items()
                    }
                    for col in inc.columns
                }
        except Exception:
            pass

        # Fetch balance sheet
        try:
            bs = t.balance_sheet
            if bs is not None and not bs.empty:
                result["yf_balance"] = {
                    str(col.date()): {
                        str(idx): (float(val) if val == val else None)
                        for idx, val in bs[col].items()
                    }
                    for col in bs.columns
                }
        except Exception:
            pass

        return result
    except Exception:
        return {}


def _fetch_fmp_data(ticker: str) -> dict:
    """Fetch all FMP data for a ticker."""
    result = {}

    key_metrics = _fmp_get("key-metrics", ticker, 10)
    if key_metrics:
        result["key_metrics"] = key_metrics

    income = _fmp_get("income-statement", ticker, 10)
    if income:
        result["income_statement"] = income

    cashflow = _fmp_get("cash-flow-statement", ticker, 10)
    if cashflow:
        result["cash_flow"] = cashflow

    ratios = _fmp_get("ratios", ticker, 10)
    if ratios:
        result["ratios"] = ratios

    return result


def fetch_all_data(force: bool = False) -> dict:
    """Fetch data for all tickers with caching."""
    # Check cache
    if not force and CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r") as f:
                cache = json.load(f)
            if time.time() - cache.get("timestamp", 0) < CACHE_TTL:
                return cache
        except (json.JSONDecodeError, KeyError):
            pass

    data = {"timestamp": time.time(), "stocks": {}}

    for ticker in TICKERS:
        print(f"Fetching data for {ticker}...")
        stock_data = {}

        # yfinance data
        yf_data = _fetch_yfinance_data(ticker)
        stock_data["yfinance"] = yf_data

        # FMP data
        fmp_data = _fetch_fmp_data(ticker)
        stock_data["fmp"] = fmp_data

        # Add static info
        name, sector = TICKER_INFO.get(ticker, (ticker, "Unknown"))
        stock_data["name"] = name
        stock_data["sector"] = sector
        stock_data["ticker"] = ticker

        data["stocks"][ticker] = stock_data

    # Save cache
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump(data, f)
    except Exception as e:
        print(f"Warning: could not write cache: {e}")

    return data


def get_universe() -> list[dict]:
    """Return list of tickers with names and sectors."""
    return [
        {"ticker": t, "name": TICKER_INFO[t][0], "sector": TICKER_INFO[t][1]}
        for t in TICKERS
    ]
