"""Storage: SQLite by default; PostgreSQL when DATABASE_URL is set.

Same DDL and same INSERT ... ON CONFLICT DO NOTHING work on both engines
(SQLite >= 3.24). The only dialect difference is the param placeholder:
"?" for sqlite3, "%s" for psycopg. Postgres needs psycopg installed:
pip install "psycopg[binary]".
"""
import os
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS trades (
    cik TEXT NOT NULL,
    ticker TEXT NOT NULL,
    issuer_name TEXT NOT NULL,
    owner_cik TEXT NOT NULL,
    owner_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT '',
    tx_date TEXT NOT NULL,
    shares REAL NOT NULL,
    price REAL NOT NULL,
    value REAL NOT NULL,
    accession TEXT NOT NULL,
    filing_url TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (accession, owner_cik, tx_date, shares, price)
)
"""

INSERT = """INSERT INTO trades
    (cik, ticker, issuer_name, owner_cik, owner_name, role, tx_date,
     shares, price, value, accession, filing_url, fetched_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT DO NOTHING"""


class Store:
    def __init__(self, database_url=None):
        url = database_url or os.environ.get("DATABASE_URL", "")
        self.is_postgres = url.startswith(("postgres://", "postgresql://"))
        if self.is_postgres:
            try:
                import psycopg
            except ImportError:
                try:
                    import psycopg2 as psycopg  # noqa: F401
                except ImportError:
                    raise RuntimeError(
                        "DATABASE_URL is Postgres but psycopg is not installed: "
                        'pip install "psycopg[binary]"'
                    )
            import psycopg

            self.conn = psycopg.connect(url)
        else:
            path = os.environ.get("INSIDER_DB", "insider.db")
            # check_same_thread=False: FastAPI runs sync endpoints in a
            # threadpool; all access is serialized by self._lock below.
            self.conn = sqlite3.connect(path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.is_postgres else sql

    def _rows(self, cursor):
        cols = [d[0] for d in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]

    def upsert_trades(self, trades):
        """Insert purchases; returns (inserted, already_present)."""
        with self._lock:
            cur = self.conn.cursor()
            inserted = 0
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            for t in trades:
                cur.execute(
                    self._sql(INSERT),
                    (
                        t["cik"],
                        t["ticker"],
                        t["issuer_name"],
                        t["owner_cik"],
                        t["owner_name"],
                        t.get("role", ""),
                        t["tx_date"],
                        t["shares"],
                        t["price"],
                        t["value"],
                        t["accession"],
                        t["filing_url"],
                        now,
                    ),
                )
                inserted += cur.rowcount
            self.conn.commit()
            return inserted, len(trades) - inserted

    def get_purchases(self, ticker=None, since_days=None):
        with self._lock:
            sql = "SELECT * FROM trades"
            params, where = [], []
            if ticker:
                where.append("ticker = ?")
                params.append(ticker.upper())
            if since_days:
                cutoff = (datetime.now(timezone.utc) - timedelta(days=int(since_days))).date().isoformat()
                where.append("tx_date >= ?")
                params.append(cutoff)
            if where:
                sql += " WHERE " + " AND ".join(where)
            sql += " ORDER BY tx_date DESC"
            cur = self.conn.execute(self._sql(sql), params)
            return self._rows(cur)
