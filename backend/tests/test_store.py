"""Store tests: upsert, dedupe, retrieval (SQLite, temp file)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from store import Store  # noqa: E402


def _trade(owner="Alice", tx_date="2026-11-01"):
    return {
        "cik": "0000320193",
        "ticker": "AAPL",
        "issuer_name": "Apple Inc.",
        "owner_cik": "o-" + owner,
        "owner_name": owner,
        "role": "Director",
        "tx_date": tx_date,
        "shares": 100.0,
        "price": 250.0,
        "value": 25000.0,
        "accession": "acc-" + owner,
        "filing_url": "https://www.sec.gov/x",
    }


def test_upsert_dedupes_and_reads_back():
    with tempfile.TemporaryDirectory() as d:
        os.environ["INSIDER_DB"] = os.path.join(d, "t.db")
        s = Store()
        inserted, already = s.upsert_trades([_trade(), _trade("Bob", "2026-11-02")])
        assert (inserted, already) == (2, 0)
        inserted, already = s.upsert_trades([_trade()])
        assert (inserted, already) == (0, 1)  # same PK: ignored, not duplicated
        rows = s.get_purchases()
        assert len(rows) == 2
        assert rows[0]["owner_name"] == "Bob"  # newest first
        assert s.get_purchases(ticker="aapl") == rows
        assert s.get_purchases(ticker="MSFT") == []
