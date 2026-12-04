import { useEffect, useState } from "react";

export async function call(path: string, body?: any) {
  const r = await fetch("/api" + path, { method: body ? "POST" : "GET", headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) { const j = await r.json().catch(() => ({ detail: r.statusText })); throw new Error(String(j.detail ?? r.statusText)); }
  return r.json();
}

export const SETTLE = "2025-06-02";
export const PAR = [["0.5", "0.040"], ["1", "0.0415"], ["2", "0.043"], ["3", "0.044"], ["5", "0.0455"], ["7", "0.047"],
  ["10", "0.048"], ["30", "0.0495"]].map(([m, r]) => ({ maturity_years: m, par_rate: r }));
export const GRID = ["0.5", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "15", "20", "25", "30"];
export const CSV = `bond_id,bond_type,face_value,coupon_rate,currency,issue_date,maturity_date,coupon_frequency,portfolio
UST-5Y,fixed,1000,0.0425,USD,2024-06-15,2029-06-15,2,CORE
UST-10Y,fixed,1000,0.0450,USD,2024-06-15,2034-06-15,2,CORE
CORP-A,fixed,1000,0.0600,USD,2023-09-30,2033-09-30,4,CREDIT
ZERO-7Y,zero,1000,0,USD,2024-01-31,2031-01-31,2,CORE`;
export const holdings = (bonds: any[]) => bonds.map((b, i) => ({ bond_id: b.bond_id, quantity: String(10 + i * 5), ytm: String(0.045 + i * 0.003) }));

export function useAsync<T = any>(fn: () => Promise<T>, deps: any[] = []) {
  const [s, set] = useState<{ data?: T; err?: string; loading: boolean }>({ loading: true });
  useEffect(() => {
    let live = true; set({ loading: true });
    fn().then((data) => live && set({ data, loading: false })).catch((e) => live && set({ err: e.message, loading: false }));
    return () => { live = false; };
  }, deps);
  return s;
}
