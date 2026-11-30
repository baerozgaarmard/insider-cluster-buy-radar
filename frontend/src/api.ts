export interface Trade {
  cik: string;
  ticker: string;
  issuer_name: string;
  owner_cik: string;
  owner_name: string;
  role: string;
  tx_date: string;
  shares: number;
  price: number;
  value: number;
  accession: string;
  filing_url: string;
}

export interface Cluster {
  cik: string;
  ticker: string;
  issuer_name: string;
  start: string;
  end: string;
  insiders: string[];
  trades: Trade[];
  total_shares: number;
  total_value: number;
}

async function get<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText} on ${url}`);
  return res.json() as Promise<T>;
}

export const api = {
  clusters: (windowDays: number, minInsiders: number, minValue: number) =>
    get<{ source: string; clusters: Cluster[]; trade_count: number }>(
      `/api/clusters?window_days=${windowDays}&min_insiders=${minInsiders}&min_value=${minValue}`,
    ),
  trades: (limit = 50) => get<{ trades: Trade[] }>(`/api/trades?limit=${limit}`),
  refresh: () =>
    fetch("/api/refresh", { method: "POST" }).then((r) => {
      if (!r.ok) throw new Error(`refresh failed: ${r.status}`);
      return r.json() as Promise<{
        fetched_purchases: number;
        inserted: number;
        already_stored: number;
        errors: string[];
      }>;
    }),
};

export const usd = (n: number) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(n);
