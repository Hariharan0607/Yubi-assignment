import { motion } from "framer-motion";
import { ReactNode } from "react";

export const C = { amber: "#ffb000", cyan: "#22d3ee", up: "#34d399", dn: "#f87171", vio: "#a78bfa", grid: "#1b2230", axis: "#6b7689" };
export const f = (x: any, d = 2) => Number(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
export const axis = { stroke: C.axis, fontSize: 11, tickLine: false, axisLine: { stroke: C.grid } } as const;
export const tip = { contentStyle: { background: "#0b0f17", border: "1px solid #232b3a", borderRadius: 6, fontFamily: "JetBrains Mono", fontSize: 12 }, labelStyle: { color: C.amber } };

export function Panel({ title, right, children, className = "" }: { title: string; right?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <motion.section initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.28 }} className={`glass rounded-lg flex flex-col min-h-0 ${className}`}>
      <header className="flex items-center justify-between px-3 py-1.5 border-b border-white/5">
        <h3 className="font-mono text-[10px] tracking-[0.18em] uppercase text-amber">{title}</h3><div className="text-xs text-slate-400">{right}</div>
      </header>
      <div className="p-3 flex-1 min-h-0">{children}</div>
    </motion.section>
  );
}

export function Stat({ label, value, sub, tone }: { label: string; value: ReactNode; sub?: ReactNode; tone?: "up" | "dn" }) {
  return (
    <div>
      <div className="font-mono text-[10px] uppercase tracking-widest text-slate-500">{label}</div>
      <div className={`font-mono text-2xl font-medium leading-tight ${tone === "up" ? "text-up" : tone === "dn" ? "text-dn" : "text-slate-100"}`}>{value}</div>
      {sub && <div className="font-mono text-[11px] text-slate-500">{sub}</div>}
    </div>
  );
}

export function Async({ s, children }: { s: { data?: any; err?: string; loading: boolean }; children: (d: any) => ReactNode }) {
  if (s.loading) return <div className="font-mono text-xs text-slate-500 animate-pulse">▌computing…</div>;
  if (s.err) return <div className="font-mono text-xs text-dn">ERR {s.err}</div>;
  return <>{children(s.data)}</>;
}

export const Select = (p: any) => <select {...p} className="bg-black/40 border border-white/10 rounded px-2 py-1 font-mono text-xs text-slate-200 outline-none focus:border-amber" />;
export const Input = (p: any) => <input {...p} className="bg-black/40 border border-white/10 rounded px-2 py-1 font-mono text-xs text-slate-200 outline-none focus:border-amber w-24" />;
