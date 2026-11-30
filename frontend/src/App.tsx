import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { BarChart } from "@/components/charts/bar-chart";
import { Bar } from "@/components/charts/bar";
import { Grid } from "@/components/charts/grid";
import { BarXAxis } from "@/components/charts/bar-x-axis";
import { ChartTooltip } from "@/components/charts/tooltip/chart-tooltip";
import { Radar, RefreshCw, ExternalLink, ChevronDown } from "lucide-react";
import { api, usd, type Cluster, type Trade } from "./api";

const WINDOWS = [7, 14, 30, 60];

export default function App() {
  const [clusters, setClusters] = useState<Cluster[]>([]);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [source, setSource] = useState<string>("live");
  const [tradeCount, setTradeCount] = useState(0);
  const [windowDays, setWindowDays] = useState(30);
  const [minInsiders, setMinInsiders] = useState(2);
  const [minValue, setMinValue] = useState(0);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [refreshMsg, setRefreshMsg] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      const [c, t] = await Promise.all([
        api.clusters(windowDays, minInsiders, minValue),
        api.trades(),
      ]);
      setClusters(c.clusters);
      setSource(c.source);
      setTradeCount(c.trade_count);
      setTrades(t.trades);
    } catch (e) {
      setError(e instanceof Error ? e.message : "failed to load");
    } finally {
      setLoading(false);
    }
  }, [windowDays, minInsiders, minValue]);

  useEffect(() => {
    setLoading(true);
    load();
  }, [load]);

  const onRefresh = async () => {
    setRefreshing(true);
    setRefreshMsg("");
    try {
      const r = await api.refresh();
      setRefreshMsg(
        `${r.fetched_purchases} purchases fetched, ${r.inserted} new stored` +
          (r.errors.length ? `, ${r.errors.length} errors (see console)` : ""),
      );
      if (r.errors.length) console.warn("refresh errors", r.errors);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "refresh failed");
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
            <Radar className="h-6 w-6 text-emerald-400" />
            Insider Cluster-Buy Radar
          </h1>
          <p className="mt-1 text-sm text-zinc-400">
            Flags a company when {minInsiders}+ distinct insiders buy its stock
            inside a {windowDays}-day window. Every trade links to its SEC Form 4
            filing.
          </p>
        </div>
        <button
          onClick={onRefresh}
          disabled={refreshing}
          className="flex items-center gap-2 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-black hover:bg-emerald-400 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
          {refreshing ? "Fetching from EDGAR…" : "Refresh from EDGAR"}
        </button>
      </header>

      {source === "sample" && (
        <p className="mb-4 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-200">
          SAMPLE data — no live trades stored yet. Hit “Refresh from EDGAR” to
          pull real Form 4 filings.
        </p>
      )}
      {error && (
        <p className="mb-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-200">
          {error}
        </p>
      )}
      {refreshMsg && (
        <p className="mb-4 text-sm text-zinc-400">{refreshMsg}</p>
      )}

      <section className="mb-6 flex flex-wrap items-center gap-4 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
        <label className="text-sm text-zinc-300">
          Window{" "}
          <select
            value={windowDays}
            onChange={(e) => setWindowDays(Number(e.target.value))}
            className="ml-1 rounded-md border border-zinc-700 bg-zinc-900 px-2 py-1"
          >
            {WINDOWS.map((w) => (
              <option key={w} value={w}>
                {w} days
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm text-zinc-300">
          Min insiders{" "}
          <select
            value={minInsiders}
            onChange={(e) => setMinInsiders(Number(e.target.value))}
            className="ml-1 rounded-md border border-zinc-700 bg-zinc-900 px-2 py-1"
          >
            {[2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm text-zinc-300">
          Min total value ${" "}
          <input
            type="number"
            min={0}
            step={10000}
            value={minValue}
            onChange={(e) => setMinValue(Number(e.target.value) || 0)}
            className="ml-1 w-32 rounded-md border border-zinc-700 bg-zinc-900 px-2 py-1"
          />
        </label>
        <span className="ml-auto text-sm text-zinc-500">
          {tradeCount} purchases stored · {clusters.length} cluster
          {clusters.length === 1 ? "" : "s"}
        </span>
      </section>

      {loading ? (
        <p className="text-zinc-400">Loading…</p>
      ) : clusters.length === 0 ? (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-8 text-center">
          <p className="text-lg font-semibold">No clusters in this window</p>
          <p className="mt-1 text-sm text-zinc-400">
            No company had {minInsiders}+ distinct insiders buying within{" "}
            {windowDays} days. Widen the window or refresh from EDGAR.
          </p>
        </div>
      ) : (
        <>
          <section className="mb-6 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
            <h2 className="mb-2 text-sm font-semibold text-zinc-300">
              Cluster value by company
            </h2>
            <BarChart
              data={clusters.map((c) => ({
                name: c.ticker,
                value: c.total_value,
              }))}
              xDataKey="name"
            >
              <Grid />
              <BarXAxis />
              <ChartTooltip />
              <Bar dataKey="value" fill="#10b981" />
            </BarChart>
          </section>

          <div className="space-y-3">
            <AnimatePresence>
              {clusters.map((c) => {
                const key = `${c.cik}-${c.start}`;
                const isOpen = open === key;
                return (
                  <motion.article
                    key={key}
                    layout
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    className="overflow-hidden rounded-xl border border-zinc-800 bg-zinc-900/60"
                  >
                    <button
                      onClick={() => setOpen(isOpen ? null : key)}
                      className="flex w-full items-center gap-4 px-4 py-3 text-left"
                    >
                      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-500/15 text-sm font-bold text-emerald-300">
                        {c.ticker}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate font-semibold">
                          {c.issuer_name}
                        </span>
                        <span className="block text-sm text-zinc-400">
                          {c.insiders.length} insiders · {c.start} → {c.end} ·{" "}
                          {c.trades.length} purchases
                        </span>
                      </span>
                      <span className="text-right">
                        <span className="block font-semibold text-emerald-300">
                          {usd(c.total_value)}
                        </span>
                        <span className="block text-sm text-zinc-400">
                          {c.total_shares.toLocaleString()} shares
                        </span>
                      </span>
                      <ChevronDown
                        className={`h-4 w-4 shrink-0 text-zinc-400 transition-transform ${isOpen ? "rotate-180" : ""}`}
                      />
                    </button>
                    <AnimatePresence>
                      {isOpen && (
                        <motion.div
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: "auto", opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          className="overflow-hidden border-t border-zinc-800"
                        >
                          <table className="w-full text-sm">
                            <thead>
                              <tr className="text-left text-zinc-500">
                                <th className="px-4 py-2 font-medium">Date</th>
                                <th className="px-4 py-2 font-medium">Insider</th>
                                <th className="px-4 py-2 font-medium">Role</th>
                                <th className="px-4 py-2 text-right font-medium">
                                  Shares
                                </th>
                                <th className="px-4 py-2 text-right font-medium">
                                  Price
                                </th>
                                <th className="px-4 py-2 text-right font-medium">
                                  Value
                                </th>
                                <th className="px-4 py-2 font-medium">Filing</th>
                              </tr>
                            </thead>
                            <tbody>
                              {c.trades.map((t) => (
                                <tr
                                  key={`${t.accession}-${t.owner_cik}-${t.tx_date}`}
                                  className="border-t border-zinc-800/60"
                                >
                                  <td className="px-4 py-2">{t.tx_date}</td>
                                  <td className="px-4 py-2">{t.owner_name}</td>
                                  <td className="px-4 py-2 text-zinc-400">
                                    {t.role || "—"}
                                  </td>
                                  <td className="px-4 py-2 text-right">
                                    {t.shares.toLocaleString()}
                                  </td>
                                  <td className="px-4 py-2 text-right">
                                    ${t.price.toFixed(2)}
                                  </td>
                                  <td className="px-4 py-2 text-right">
                                    {usd(t.value)}
                                  </td>
                                  <td className="px-4 py-2">
                                    <a
                                      href={t.filing_url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="inline-flex items-center gap-1 text-emerald-400 hover:underline"
                                    >
                                      Form 4
                                      <ExternalLink className="h-3 w-3" />
                                    </a>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </motion.article>
                );
              })}
            </AnimatePresence>
          </div>
        </>
      )}

      <section className="mt-8">
        <h2 className="mb-2 text-sm font-semibold text-zinc-300">
          Recent purchases
        </h2>
        {trades.length === 0 ? (
          <p className="text-sm text-zinc-500">
            No purchases stored yet — refresh from EDGAR.
          </p>
        ) : (
          <ul className="divide-y divide-zinc-800 rounded-xl border border-zinc-800 bg-zinc-900/60">
            {trades.slice(0, 20).map((t) => (
              <li
                key={`${t.accession}-${t.owner_cik}-${t.tx_date}`}
                className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 text-sm"
              >
                <span className="font-semibold text-emerald-300">{t.ticker}</span>
                <span className="text-zinc-400">{t.tx_date}</span>
                <span className="flex-1 truncate">{t.owner_name}</span>
                <span className="text-zinc-400">
                  {t.shares.toLocaleString()} @ ${t.price.toFixed(2)}
                </span>
                <span className="font-medium">{usd(t.value)}</span>
                <a
                  href={t.filing_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-emerald-400 hover:underline"
                >
                  Form 4 <ExternalLink className="h-3 w-3" />
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>

      <footer className="mt-8 text-xs text-zinc-500">
        Data: SEC EDGAR Form 4 filings (open-market purchases only, code P).
        Non-derivative transactions only; amendments (Form 4/A) excluded.
        Nothing here is investment advice.
      </footer>
    </div>
  );
}
