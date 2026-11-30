"""Cluster detection: >=2 distinct insiders buying one company in a window.

A cluster is a maximal set of open-market purchases of one issuer where at
least `min_insiders` distinct insiders bought inside a rolling window of
`window_days` days, with combined value >= `min_value`. Overlapping
candidate windows for the same issuer collapse to the strongest one.
"""
from datetime import date, timedelta


def _d(iso):
    return date.fromisoformat(iso)


def detect_clusters(trades, window_days=30, min_insiders=2, min_value=0.0):
    """trades: purchase dicts with cik, tx_date, owner_name, shares, value.

    Returns clusters sorted by total value desc. Each cluster:
    {cik, ticker, issuer_name, start, end, insiders, trades,
     total_shares, total_value}.
    """
    by_cik = {}
    for t in trades:
        by_cik.setdefault(t["cik"], []).append(t)
    candidates = []
    for cik, ts in by_cik.items():
        ts = sorted(ts, key=lambda t: t["tx_date"])
        for i, start_trade in enumerate(ts):
            start = _d(start_trade["tx_date"])
            end = start + timedelta(days=window_days)
            window = [t for t in ts[i:] if _d(t["tx_date"]) <= end]
            insiders = sorted({t["owner_name"] for t in window})
            total_value = round(sum(t["value"] for t in window), 2)
            if len(insiders) >= min_insiders and total_value >= min_value:
                candidates.append(
                    {
                        "cik": cik,
                        "ticker": window[0]["ticker"],
                        "issuer_name": window[0]["issuer_name"],
                        "start": start_trade["tx_date"],
                        "end": max(t["tx_date"] for t in window),
                        "insiders": insiders,
                        "trades": window,
                        "total_shares": sum(t["shares"] for t in window),
                        "total_value": total_value,
                    }
                )
    # Strongest first; drop any candidate whose trades are a subset of a
    # stronger cluster for the same issuer.
    candidates.sort(key=lambda c: (len(c["insiders"]), c["total_value"]), reverse=True)
    kept = []
    for cand in candidates:
        cand_keys = {
            (t["accession"], t["owner_cik"], t["tx_date"]) for t in cand["trades"]
        }
        if any(
            cand["cik"] == k["cik"]
            and cand_keys
            <= {(t["accession"], t["owner_cik"], t["tx_date"]) for t in k["trades"]}
            for k in kept
        ):
            continue
        kept.append(cand)
    kept.sort(key=lambda c: c["total_value"], reverse=True)
    return kept
