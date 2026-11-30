"""Build fixtures/sample_trades.json from the live database.

Run after a real refresh. The file contains ONLY trades fetched from SEC
EDGAR Form 4 filings by backend/edgar.py -- nothing hand-written.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from store import Store  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "fixtures", "sample_trades.json")


def main():
    store = Store()
    trades = store.get_purchases()
    for t in trades:
        t.pop("fetched_at", None)
    data = {
        "label": "SAMPLE",
        "fetched": "2026-11-30",
        "source": "SEC EDGAR Form 4 filings (open-market purchases, code P)",
        "note": "Real records fetched live by backend/edgar.py. "
        "Every trade links to its source filing on sec.gov.",
        "trades": trades,
    }
    with open(OUT, "w") as f:
        json.dump(data, f, indent=2)
    print(f"wrote {len(trades)} trades to {OUT}")


if __name__ == "__main__":
    main()
