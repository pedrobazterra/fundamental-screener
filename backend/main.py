import os
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from data_fetcher import fetch_all_data, get_universe
from scoring import compute_scores, get_stock_detail
import time

app = FastAPI(title="Fundamental Quality Screener API")

origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
frontend_url = os.getenv("FRONTEND_URL")
if frontend_url:
    origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory data store
_data_cache: dict = {}
_scores_cache: list = []
_last_fetch: float = 0


def _ensure_data(force: bool = False):
    global _data_cache, _scores_cache, _last_fetch
    if force or not _data_cache:
        _data_cache = fetch_all_data(force=force)
        _scores_cache = compute_scores(_data_cache)
        _last_fetch = _data_cache.get("timestamp", time.time())


@app.on_event("startup")
async def startup():
    _ensure_data()


@app.get("/api/universe")
def api_universe():
    return {"universe": get_universe()}


@app.get("/api/scores")
def api_scores(
    w1: float = Query(25, ge=0, le=100, description="Capital Efficiency weight"),
    w2: float = Query(25, ge=0, le=100, description="Cash Flow Quality weight"),
    w3: float = Query(20, ge=0, le=100, description="Balance Sheet Strength weight"),
    w4: float = Query(20, ge=0, le=100, description="Earnings Predictability weight"),
    w5: float = Query(10, ge=0, le=100, description="Valuation Discipline weight"),
    sector: str = Query("", description="Filter by sector"),
):
    _ensure_data()
    weights = {"w1": w1, "w2": w2, "w3": w3, "w4": w4, "w5": w5}
    results = compute_scores(_data_cache, weights)

    if sector:
        results = [r for r in results if r["sector"] == sector]
        # Re-rank after filtering
        for idx, r in enumerate(results):
            r["rank"] = idx + 1

    return {
        "scores": results,
        "last_updated": _last_fetch,
        "weights": weights,
    }


@app.get("/api/stock/{ticker}")
def api_stock_detail(ticker: str):
    _ensure_data()
    ticker = ticker.upper()
    detail = get_stock_detail(ticker, _data_cache, _scores_cache)
    if detail is None:
        return {"error": f"Ticker {ticker} not found"}
    return detail


@app.get("/api/refresh")
def api_refresh():
    _ensure_data(force=True)
    return {"status": "ok", "timestamp": _last_fetch, "stocks_count": len(_data_cache.get("stocks", {}))}
