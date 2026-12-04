import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";
import { CSV, call } from "./api";
import { BondExplorer, CommandCenter, CurveStudio, Observatory, PortfolioHub, PricingWorkbench, RiskCenter, ScenarioLab } from "./screens";

const TABS = ["Command", "Bonds", "Pricing", "Curves", "Risk", "Scenarios", "Portfolio", "Performance"];
const TAPE = ["UST 2Y 4.30", "UST 5Y 4.55", "UST 10Y 4.80", "UST 30Y 4.95", "2s10s +50bp", "5s30s +40bp", "ACT/ACT ICMA", "DECIMAL(40)", "NEWTON→BISECT"];

export default function App() {
  const [tab, setTab] = useState(0); const [bonds, setBonds] = useState<any[]>([]); const [log, setLog] = useState<any[]>([]); const [now, setNow] = useState(new Date());
  const [boot, setBoot] = useState("connecting…");
  useEffect(() => {
    (async () => {
      try { await call("/bonds/import", { csv: CSV }); setBonds(await call("/bonds")); setBoot("LIVE"); } catch (e: any) { setBoot("API OFFLINE · start uvicorn on :8000"); }
    })();
    const t = setInterval(() => setNow(new Date()), 1000);
    const k = (e: KeyboardEvent) => { const m = /^F([1-8])$/.exec(e.key); if (m) { e.preventDefault(); setTab(+m[1] - 1); } };
    window.addEventListener("keydown", k); return () => { clearInterval(t); window.removeEventListener("keydown", k); };
  }, []);
  const note = (id: string, msg: string) => setLog((l) => [{ time: new Date().toLocaleTimeString("en-GB"), id, msg }, ...l].slice(0, 30));
  const P = { bonds, note, log };
  const screens = [<CommandCenter {...P} />, <BondExplorer {...P} />, <PricingWorkbench {...P} />, <CurveStudio />, <RiskCenter {...P} />, <ScenarioLab {...P} />, <PortfolioHub {...P} />, <Observatory />];
  return (
    <div className="h-full flex flex-col">
      <div className="overflow-hidden border-b border-white/5 bg-black/40 py-1 font-mono text-[11px] text-slate-400"><div className="tape inline-block">{[...TAPE, ...TAPE, ...TAPE, ...TAPE].map((t, i) => <span key={i} className="mx-6"><span className="text-amber">◆</span> {t}</span>)}</div></div>
      <header className="flex items-center gap-4 px-4 py-2 border-b border-white/10">
        <div className="font-mono font-bold tracking-widest text-amber text-sm">YIELD<span className="text-slate-100">FORGE</span></div>
        <nav className="flex gap-1 flex-1">{TABS.map((t, i) => (
          <button key={t} onClick={() => setTab(i)} className={`relative px-3 py-1 rounded font-mono text-[11px] uppercase tracking-wider ${tab === i ? "text-black" : "text-slate-400 hover:text-slate-100"}`}>
            {tab === i && <motion.span layoutId="pill" className="absolute inset-0 bg-amber rounded" transition={{ type: "spring", stiffness: 500, damping: 40 }} />}
            <span className="relative"><span className="opacity-60">F{i + 1}</span> {t}</span></button>))}</nav>
        <div className="font-mono text-[11px] text-slate-400">{now.toISOString().slice(0, 19).replace("T", " ")}Z</div>
      </header>
      <main className="flex-1 min-h-0 overflow-auto p-3">
        {bonds.length ? <AnimatePresence mode="wait"><motion.div key={tab} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }} className="h-full">{screens[tab]}</motion.div></AnimatePresence>
          : <div className="h-full grid place-items-center font-mono text-sm text-slate-500">{boot}</div>}
      </main>
      <footer className="flex justify-between px-4 py-1 border-t border-white/10 bg-black/40 font-mono text-[10px] text-slate-500">
        <span><span className={boot === "LIVE" ? "text-up" : "text-dn"}>●</span> {boot}</span><span>DETERMINISTIC · DECIMAL(40) · F1–F8 NAVIGATE</span></footer>
    </div>
  );
}
