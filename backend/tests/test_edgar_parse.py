"""Form 4 parsing tests. The main fixture is a REAL filing fetched from
EDGAR on 2026-11-30 (Apple, accession 0001140361-26-045775); the purchase
case is a synthetic doc in the exact same schema, labelled as such.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from edgar import parse_form4  # noqa: E402

FIXTURES = os.path.join(os.path.dirname(__file__), "..", "fixtures")

PURCHASE_XML = """<?xml version="1.0"?>
<ownershipDocument>
  <issuer><issuerCik>0000320193</issuerCik><issuerName>Apple Inc.</issuerName>
  <issuerTradingSymbol>AAPL</issuerTradingSymbol></issuer>
  <reportingOwner>
    <reportingOwnerId><rptOwnerCik>0001234567</rptOwnerCik>
    <rptOwnerName>Doe Jane</rptOwnerName></reportingOwnerId>
    <reportingOwnerRelationship><isDirector>true</isDirector>
    <isOfficer>false</isOfficer><officerTitle></officerTitle></reportingOwnerRelationship>
  </reportingOwner>
  <nonDerivativeTable>
    <nonDerivativeTransaction>
      <transactionDate><value>2026-11-20</value></transactionDate>
      <transactionCoding><transactionCode>P</transactionCode></transactionCoding>
      <transactionAmounts>
        <transactionShares><value>1000</value></transactionShares>
        <transactionPricePerShare><value>250.00</value></transactionPricePerShare>
        <transactionAcquiredDisposedCode><value>A</value></transactionAcquiredDisposedCode>
      </transactionAmounts>
    </nonDerivativeTransaction>
    <nonDerivativeTransaction>
      <transactionDate><value>2026-11-21</value></transactionDate>
      <transactionCoding><transactionCode>S</transactionCode></transactionCoding>
      <transactionAmounts>
        <transactionShares><value>not-a-number</value></transactionShares>
        <transactionPricePerShare><value>250.00</value></transactionPricePerShare>
        <transactionAcquiredDisposedCode><value>D</value></transactionAcquiredDisposedCode>
      </transactionAmounts>
    </nonDerivativeTransaction>
  </nonDerivativeTable>
</ownershipDocument>
"""


def test_real_fixture_aapl_sale():
    with open(os.path.join(FIXTURES, "form4_aapl_2026-11-25.xml"), "rb") as f:
        doc = parse_form4(f.read())
    assert doc["issuer"] == "Apple Inc."
    assert doc["ticker"] == "AAPL"
    assert doc["owner"] == "Newstead Jennifer"
    assert doc["is_officer"] is True
    assert doc["is_director"] is False
    assert doc["title"] == "SVP, GC and Government Affairs"
    assert len(doc["trades"]) == 1
    tx = doc["trades"][0]
    assert tx == {
        "date": "2026-11-24",
        "code": "S",
        "acquired_disposed": "D",
        "shares": 2398.0,
        "price": 347.56,
    }


def test_purchase_extracted_and_bad_row_skipped():
    doc = parse_form4(PURCHASE_XML.encode())
    assert doc["owner"] == "Doe Jane"
    assert doc["is_director"] is True
    assert len(doc["trades"]) == 1  # malformed sale row skipped, not fatal
    tx = doc["trades"][0]
    assert tx["code"] == "P" and tx["acquired_disposed"] == "A"
    assert tx["shares"] == 1000.0 and tx["price"] == 250.0


def test_boolean_flags_accept_1_and_0():
    xml = PURCHASE_XML.replace("<isDirector>true</isDirector>", "<isDirector>1</isDirector>")
    xml = xml.replace("<isOfficer>false</isOfficer>", "<isOfficer>0</isOfficer>")
    doc = parse_form4(xml.encode())
    assert doc["is_director"] is True
    assert doc["is_officer"] is False
