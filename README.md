<div align="center">

<!-- Header -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:3d0000,100:e5383b&height=210&section=header&text=Insider%20Cluster-Buy%20Radar&fontColor=ffffff&fontSize=40&fontAlignY=35&desc=When%20Executives%20Buy%20Together&descAlignY=57&animation=fadeIn" width="100%" alt="Insider Cluster-Buy Radar" />

<a href="https://git.io/typing-svg">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=20&pause=1000&color=E5383B&center=true&vCenter=true&width=680&lines=2%2B+insiders+buying+together+%3D+a+cluster;Every+trade+links+to+its+SEC+Form+4;Real+Salesforce+cluster%3A+%2425.5M%2C+verified+live;Open-market+buys+only+%E2%80%94+no+invented+trades" alt="Typing SVG" />
</a>

<br />

<p>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/Tests-10%2F10_passing-22c55e?style=for-the-badge" alt="Tests 10/10 passing" />
  <img src="https://img.shields.io/badge/SEC_EDGAR-Live_Form_4-e5383b?style=for-the-badge" alt="SEC EDGAR live Form 4" />
  <img src="https://img.shields.io/badge/License-MIT-1f2937?style=for-the-badge" alt="License MIT" />
</p>

<h5><i>⚡️ Fast prototypes, production-grade craft, zero boilerplate. The best code is the code that ships. ⚡️</i></h5>

</div>

### 🚀 Live demo

**[insider-cluster-buy-radar-frontend.vercel.app](https://insider-cluster-buy-radar-frontend.vercel.app)** — the UI, hosted on Vercel. Cluster data comes from the FastAPI backend and its SQLite database, so the hosted UI loads but needs the backend running locally — clone the repo and follow **Run it** below. Want the whole app live, not just the UI? The backend is a plain FastAPI app — deploy it as a web service on Railway or Render with the same commands in **Run it** (Vercel's serverless functions can't run it).

### 📸 Screenshots

![Cluster feed — 2 real Salesforce clusters](docs/screenshots/clusters.png)

![Cluster detail — every trade links to its SEC Form 4 filing](docs/screenshots/cluster-detail.png)

---

### 👋 About

```console
$ whoami
insider cluster-buy radar · fastapi + react · dehradun, in

$ focus --current
sec form 4 · cluster detection · filing-linked evidence

$ cat /etc/motd
one insider buying is noise. several buying together is a signal.
```

Alert when several executives at one company buy their own stock at the same time.

A cluster = **2+ distinct insiders** buying the same company inside a rolling window
(default 30 days). Every trade links back to its source SEC Form 4 filing.

---

### ⚡ What is real vs demo

- **Real:** every trade in the database comes from a live SEC EDGAR Form 4
  filing (open-market purchases only, transaction code `P`, acquired `A`).
  Run `POST /api/refresh` to pull them. Nothing is invented.
- **SAMPLE dataset:** `backend/fixtures/sample_trades.json` holds 12 real Form 4
  purchase records fetched from EDGAR on 2026-11-30 (Intel, Oracle,
  Salesforce — see the file for accessions and filing URLs).
  The UI shows it only when the database is empty, labelled SAMPLE.
- **Fixture:** `backend/fixtures/form4_aapl_2026-11-25.xml` is a real Apple
  Form 4 (a sale, used by the parser test).

---

### 📊 Verified end-to-end (2026-11-30)

- `POST /api/refresh?tickers=INTC,ORCL,CRM&since_days=800&max_per_cik=100` →
  12 purchases fetched, 12 stored, 0 errors. Cluster detection on that
  real data finds **2 clusters, both Salesforce (CRM)**:
  - 2025-12-05 → 2025-12-17: Mason Morfit (96,000 @ $260.58) + David Blair
    Kirk (1,936 @ $258.64) — 97,936 shares, **$25,516,402.20**.
  - 2026-03-18 → 2026-03-19: David Blair Kirk (2,570 @ $194.62) + Laura
    Alber (2,571 @ ~$194.58) — 5,141 shares, **$1,000,444.41**.
  Also in the data: Intel CEO Lip-Bu Tan bought 150,000 shares @ $64.73 on
  2026-11-02 ($9,709,680) and 105,263 @ $95.00 on 2026-08-11 ($9,999,985) —
  no cluster, correctly, since he was the only buyer in each window.
  A wider probe (10 mega-caps × 40 filings) found no other purchases:
  open-market insider buying is rare at mega-caps.

---

### 🛠 Tech Stack

<div align="center">
  <img src="https://skillicons.dev/icons?i=python,fastapi,react,ts,vite,sqlite&perline=9" alt="Tech Stack" />
</div>

---

### ▶ Run it

```bash
# backend (port 8123)
cd backend
python3 -m venv ../.venv && ../.venv/bin/pip install -r requirements.txt
../.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8123

# frontend (Vite dev server proxies /api to the backend)
cd ../frontend
npm install
npm run dev   # http://localhost:5173
```

Production frontend build: `npm run build` (output in `frontend/dist`).

---

### 🔌 API

- `GET /api/health` — status + which database is active
- `GET /api/companies` — the default watchlist
- `POST /api/refresh?tickers=AAPL,MSFT&since_days=60&max_per_cik=25` —
  fetch recent Form 4 purchases from EDGAR and store them. Slow by design:
  one request per filing, EDGAR fair-access pacing (max 10 req/sec).
- `GET /api/clusters?window_days=30&min_insiders=2&min_value=0`
- `GET /api/trades?ticker=INTC&limit=100`
- `GET /api/sample` — the labelled SAMPLE dataset

---

### 💾 Storage

SQLite by default (`backend/insider.db`). PostgreSQL when `DATABASE_URL` is
set to a `postgres://` URL — install the driver first:

```bash
pip install "psycopg[binary]"
DATABASE_URL=postgres://user:pass@host:5432/db uvicorn app:app
```

Same schema and queries on both engines.

---

### 🧠 How it works

1. **EDGAR fetch** (`backend/edgar.py`): resolves tickers via
   `sec.gov/files/company_tickers.json`, lists Form 4 filings from
   `data.sec.gov/submissions/CIK….json`, fetches the raw ownership XML from
   `www.sec.gov/Archives/edgar/data/{cik}/{accession}/form4.xml` and parses
   it. Note: the `xslF345X06/form4.xml` path serves XSL-rendered HTML, not
   parseable XML — the raw document is `form4.xml` at the filing root.
2. **Cluster detection** (`backend/clusters.py`): groups purchases by issuer,
   slides a window over trade dates, keeps windows with ≥ N distinct insiders,
   collapses overlapping windows to the strongest one.
3. **UI** (React + Vite): alert feed with filters, per-cluster insider detail
   with filing links, and a Bklit bar chart of cluster value
   (`@bklit/bar-chart` via the shadcn registry) with Motion animations.

---

### 🧪 Tests

```bash
cd backend && ../.venv/bin/python -m pytest tests/ -q   # 10 passed (2026-11-30)
cd frontend && npm run build                              # passes
```

---

### ⚠ Known limits

- Non-derivative transactions only; derivative (options) buys are ignored.
- Form 4 amendments (4/A) are skipped.
- EDGAR's submissions index lists only recent filings; `since_days` beyond
  ~1 year may miss older ones (use the `files` entries for full history).
- The default watchlist is 9 mega-caps, where open-market insider buying is
  rare — most Form 4s there are sales. Add tickers via the refresh `tickers`
  parameter to widen the net.
- Some filers write relationship flags as `1`/`0` instead of `true`/`false`;
  the parser accepts both (found in a real Intel filing).
- Refresh is synchronous and can take minutes for many tickers.
- This is not investment advice.

---

<div align="center">
  <i>Built by <a href="https://github.com/baerozgaarmard">Ayush Bhatt</a> · Creative Engineer — Dehradun, IN</i>
</div>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:3d0000,100:e5383b&height=120&section=footer" width="100%" />
