"""Fetch and parse real SEC Form 4 insider filings from EDGAR.

Endpoints used (all public, no key needed):
- https://data.sec.gov/submissions/CIK{cik:010d}.json  (company filings index)
- https://www.sec.gov/files/company_tickers.json       (ticker -> CIK map)
- https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/form4.xml
  (raw ownership XML; the xslF345X06/form4.xml path is the XSL-rendered
  HTML version, not parseable XML -- verified 2026-11-30)

EDGAR fair-access rules: a descriptive User-Agent header is required and
requests are capped at 10/sec. We sleep 0.15s between calls.
"""
import gzip
import json
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta

USER_AGENT = "insider-radar/1.0 (contact: ayushbhatt207@gmail.com)"
BASE_DATA = "https://data.sec.gov"
BASE_WWW = "https://www.sec.gov"
TICKERS_URL = f"{BASE_WWW}/files/company_tickers.json"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    try:
        return gzip.decompress(raw)
    except Exception:
        return raw


def _get_json(url):
    return json.loads(_get(url))


def resolve_ticker(ticker):
    """Ticker symbol -> 10-digit CIK string, via EDGAR's official map."""
    data = _get_json(TICKERS_URL)
    want = ticker.strip().upper()
    for entry in data.values():
        if entry["ticker"].upper() == want:
            return str(entry["cik_str"]).zfill(10)
    raise ValueError(f"ticker not found in EDGAR company list: {ticker}")


def list_form4(cik, since_days=60, limit=25):
    """Recent Form 4 filings for a CIK: [{accession, filing_date}]."""
    cik10 = str(cik).zfill(10)
    subs = _get_json(f"{BASE_DATA}/submissions/CIK{cik10}.json")
    recent = subs["filings"]["recent"]
    cutoff = (date.today() - timedelta(days=since_days)).isoformat()
    out = []
    for acc, fdate, form in zip(
        recent["accessionNumber"], recent["filingDate"], recent["form"]
    ):
        if form != "4" or fdate < cutoff:
            continue
        out.append({"accession": acc, "filing_date": fdate})
        if len(out) >= limit:
            break
    return out


def fetch_form4_xml(cik, accession):
    """Raw ownership XML for one filing; falls back to the filing index."""
    cik_int = str(int(str(cik)))
    acc = accession.replace("-", "")
    url = f"{BASE_WWW}/Archives/edgar/data/{cik_int}/{acc}/form4.xml"
    try:
        return _get(url)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    # Fallback: find the .xml document in the filing index.
    idx = _get_json(f"{BASE_WWW}/Archives/edgar/data/{cik_int}/{acc}/index.json")
    for item in idx["directory"]["item"]:
        if item["name"].lower().endswith(".xml"):
            return _get(
                f"{BASE_WWW}/Archives/edgar/data/{cik_int}/{acc}/{item['name']}"
            )
    raise ValueError(f"no XML document found for {accession}")


def _text(el, path, default=""):
    found = el.find(path)
    return (found.text or "").strip() if found is not None else default


def _bool(el, path):
    # EDGAR filings use "true"/"false"; some filers use "1"/"0".
    return _text(el, path).lower() in ("true", "1")


def parse_form4(xml_bytes):
    """Parse raw Form 4 ownership XML.

    Returns {issuer, ticker, cik, owner, owner_cik, is_officer, is_director,
    title, trades: [{date, code, acquired_disposed, shares, price}]}.
    Only non-derivative transactions are returned. Rows with non-numeric
    shares/price are skipped, not fatal.
    """
    root = ET.fromstring(xml_bytes)
    rel = root.find("reportingOwner/reportingOwnerRelationship")
    trades = []
    for tx in root.iter("nonDerivativeTransaction"):
        try:
            shares = float(_text(tx, "transactionAmounts/transactionShares/value"))
            price = float(
                _text(tx, "transactionAmounts/transactionPricePerShare/value")
            )
        except ValueError:
            continue  # malformed amounts: skip the row, keep the filing
        trades.append(
            {
                "date": _text(tx, "transactionDate/value"),
                "code": _text(tx, "transactionCoding/transactionCode"),
                "acquired_disposed": _text(
                    tx, "transactionAmounts/transactionAcquiredDisposedCode/value"
                ),
                "shares": shares,
                "price": price,
            }
        )
    return {
        "issuer": _text(root, "issuer/issuerName"),
        "ticker": _text(root, "issuer/issuerTradingSymbol"),
        "cik": _text(root, "issuer/issuerCik"),
        "owner": _text(root, "reportingOwner/reportingOwnerId/rptOwnerName"),
        "owner_cik": _text(root, "reportingOwner/reportingOwnerId/rptOwnerCik"),
        "is_officer": _bool(rel, "isOfficer") if rel is not None else False,
        "is_director": _bool(rel, "isDirector") if rel is not None else False,
        "title": _text(rel, "officerTitle") if rel is not None else "",
        "trades": trades,
    }


def filing_url(cik, accession):
    cik_int = str(int(str(cik)))
    return (
        f"{BASE_WWW}/Archives/edgar/data/{cik_int}/{accession.replace('-', '')}/"
        f"{accession}-index.html"
    )


def fetch_recent_purchases(tickers, since_days=60, max_per_cik=25):
    """Open-market purchases (code P, acquired A) for each ticker.

    Returns (purchases, errors). Each purchase carries the source filing URL.
    """
    purchases, errors = [], []
    for ticker in tickers:
        try:
            cik = resolve_ticker(ticker)
        except Exception as e:
            errors.append(f"{ticker}: {e}")
            continue
        try:
            filings = list_form4(cik, since_days=since_days, limit=max_per_cik)
        except Exception as e:
            errors.append(f"{ticker}: submissions fetch failed: {e}")
            continue
        for filing in filings:
            try:
                doc = parse_form4(fetch_form4_xml(cik, filing["accession"]))
            except Exception as e:
                errors.append(f"{ticker} {filing['accession']}: {e}")
                continue
            role = doc["title"] or ("Officer" if doc["is_officer"] else "")
            if doc["is_director"]:
                role = (role + " / Director").strip(" /")
            for tx in doc["trades"]:
                if tx["code"] == "P" and tx["acquired_disposed"] == "A":
                    purchases.append(
                        {
                            "cik": doc["cik"],
                            "ticker": doc["ticker"] or ticker.upper(),
                            "issuer_name": doc["issuer"],
                            "owner_cik": doc["owner_cik"],
                            "owner_name": doc["owner"],
                            "role": role,
                            "tx_date": tx["date"],
                            "shares": tx["shares"],
                            "price": tx["price"],
                            "value": round(tx["shares"] * tx["price"], 2),
                            "accession": filing["accession"],
                            "filing_url": filing_url(cik, filing["accession"]),
                        }
                    )
            time.sleep(0.15)  # EDGAR fair access: max 10 req/sec
    return purchases, errors
