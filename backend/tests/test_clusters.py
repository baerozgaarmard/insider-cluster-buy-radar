"""Cluster detection tests on fixed trade sets (no network)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from clusters import detect_clusters  # noqa: E402


def trade(cik, ticker, owner, tx_date, shares=100, price=10.0, accession="acc"):
    return {
        "cik": cik,
        "ticker": ticker,
        "issuer_name": ticker + " Inc.",
        "owner_cik": "o-" + owner,
        "owner_name": owner,
        "tx_date": tx_date,
        "shares": shares,
        "price": price,
        "value": shares * price,
        "accession": accession + owner,
        "filing_url": "https://www.sec.gov/x",
    }


def test_two_insiders_within_window_cluster():
    trades = [
        trade("1", "ACME", "Alice", "2026-11-01"),
        trade("1", "ACME", "Bob", "2026-11-20"),
    ]
    clusters = detect_clusters(trades, window_days=30)
    assert len(clusters) == 1
    c = clusters[0]
    assert c["insiders"] == ["Alice", "Bob"]
    assert c["total_value"] == 2000.0
    assert c["total_shares"] == 200
    assert c["start"] == "2026-11-01" and c["end"] == "2026-11-20"


def test_same_insiders_far_apart_is_not_a_cluster():
    trades = [
        trade("1", "ACME", "Alice", "2026-09-01"),
        trade("1", "ACME", "Bob", "2026-11-20"),
    ]
    assert detect_clusters(trades, window_days=30) == []


def test_single_insider_is_not_a_cluster():
    trades = [
        trade("1", "ACME", "Alice", "2026-11-01"),
        trade("1", "ACME", "Alice", "2026-11-02"),
    ]
    assert detect_clusters(trades, window_days=30) == []


def test_min_value_filter():
    trades = [
        trade("1", "ACME", "Alice", "2026-11-01", shares=10, price=1.0),
        trade("1", "ACME", "Bob", "2026-11-02", shares=10, price=1.0),
    ]
    assert detect_clusters(trades, window_days=30, min_value=100.0) == []
    assert len(detect_clusters(trades, window_days=30, min_value=10.0)) == 1


def test_overlapping_windows_collapse_to_one_cluster():
    trades = [
        trade("1", "ACME", "Alice", "2026-11-01"),
        trade("1", "ACME", "Bob", "2026-11-05"),
        trade("1", "ACME", "Carol", "2026-11-10"),
    ]
    clusters = detect_clusters(trades, window_days=30)
    assert len(clusters) == 1
    assert clusters[0]["insiders"] == ["Alice", "Bob", "Carol"]


def test_different_companies_do_not_mix():
    trades = [
        trade("1", "ACME", "Alice", "2026-11-01"),
        trade("2", "BETA", "Bob", "2026-11-02"),
    ]
    assert detect_clusters(trades, window_days=30) == []
