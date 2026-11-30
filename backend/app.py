"""Insider Cluster-Buy Radar API.

Real data only: every trade comes from a live SEC EDGAR Form 4 filing, or
from the labelled SAMPLE dataset (fixtures/sample_trades.json) when the DB
is empty and no refresh has run.
"""
import json
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from clusters import detect_clusters
from edgar import fetch_recent_purchases
from store import Store

WATCHLIST = ["AAPL", "MSFT", "NVDA", "TSLA", "META", "JPM", "AMD", "PLTR", "COIN"]
SAMPLE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_trades.json")

app = FastAPI(title="Insider Cluster-Buy Radar")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
store = Store()


@app.get("/api/health")
def health():
    return {"status": "ok", "db": "postgres" if store.is_postgres else "sqlite"}


@app.get("/api/companies")
def companies():
    return {"watchlist": WATCHLIST}


@app.post("/api/refresh")
def refresh(tickers: str = ",".join(WATCHLIST), since_days: int = 60, max_per_cik: int = 25):
    """Fetch recent Form 4 purchases from EDGAR and store them.

    Takes a while (one request per filing, EDGAR fair-access pacing).
    """
    purchases, errors = fetch_recent_purchases(
        [t.strip().upper() for t in tickers.split(",") if t.strip()],
        since_days=since_days,
        max_per_cik=max_per_cik,
    )
    inserted, already = store.upsert_trades(purchases)
    return {
        "fetched_purchases": len(purchases),
        "inserted": inserted,
        "already_stored": already,
        "errors": errors,
    }


@app.get("/api/clusters")
def clusters(window_days: int = 30, min_insiders: int = 2, min_value: float = 0.0):
    trades = store.get_purchases()
    return {
        "source": "live" if trades else "sample",
        "clusters": detect_clusters(trades, window_days, min_insiders, min_value),
        "trade_count": len(trades),
    }


@app.get("/api/trades")
def trades(ticker: str = "", limit: int = 100):
    return {"trades": store.get_purchases(ticker or None)[:limit]}


@app.get("/api/sample")
def sample():
    """Labelled SAMPLE dataset: real Form 4 purchase records fetched from
    EDGAR (see fixtures/sample_trades.json for fetch dates)."""
    with open(SAMPLE_PATH) as f:
        data = json.load(f)
    return data
