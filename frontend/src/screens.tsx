import { useState } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from "recharts";
import { GRID, PAR, SETTLE, call, holdings, useAsync } from "./api";
import { Async, C, Input, Panel, Select, Stat, axis, f, tip } from "./ui";

const chart = (h = 220) => ({ width: "100%" as const, height: h });
const Grid = () => <CartesianGrid stroke={C.grid} strokeDasharray="2 4" vertical={false} />;
const curveReq = { par_quotes: PAR, grid_years: GRID };
const pct = (x: any) => `${f(Number(x) * 100, 2)}%`;
const priceReq = (b: any, y: string) => ({ bond: b, settlement_date: SETTLE, yield_to_maturity: y });

function BondPick({ bonds, id, set }: any) {
  return <Select value={id} onChange={(e: any) => set(e.target.value)}>{bonds.map((b: any) => <option key={b.bond_id}>{b.bond_id}</option>)}</Select>;
}

/* 1 ─ Command Center */
export function CommandCenter({ bonds, log }: any) {
  const curve = useAsync(() => call("/yieldcurve", curveReq));
  const port = useAsync(() => call("/portfolio", { settlement_date: SETTLE, holdings: holdings(bonds) }), [bonds.length]);
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min">
      <Panel title="Portfolio Overview" className="col-span-8" right={`${bonds.length} positions · USD`}>
        <Async s={port}>{(p: any) => (
          <div className="grid grid-cols-4 gap-4 items-end">
            <div className="col-span-2"><div className="font-mono text-[10px] tracking-widest text-slate-500 uppercase">Market value</div>
              <div className="font-mono text-5xl text-amber tracking-tight">{f(p.market_value, 0)}</div></div>
            <Stat label="Portfolio YTM" value={pct(p.ytm)} />
            <Stat label="DV01" value={f(p.dv01, 2)} sub="USD / bp" />
          </div>)}</Async>
        <div className="mt-3"><Async s={curve}>{(c: any) => (<ResponsiveContainer {...chart(190)}>
          <AreaChart data={c.grid.map((r: any) => ({ t: Number(r.t), spot: Number(r.spot) * 100 }))}>
            <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={C.amber} stopOpacity={0.35} /><stop offset="1" stopColor={C.amber} stopOpacity={0} /></linearGradient></defs>
            <Grid /><XAxis dataKey="t" {...axis} unit="y" /><YAxis {...axis} domain={["auto", "auto"]} unit="%" /><Tooltip {...tip} />
            <Area dataKey="spot" stroke={C.amber} fill="url(#g)" strokeWidth={2} name="Spot %" /></AreaChart></ResponsiveContainer>)}</Async></div>
      </Panel>
      <Panel title="Risk Summary" className="col-span-4">
        <Async s={port}>{(p: any) => (<div className="space-y-4"><Stat label="Mod. duration" value={f(p.duration, 3)} sub="MV-weighted" />
          <Stat label="Convexity" value={f(p.convexity, 2)} /><Stat label="Largest DV01 share" value={pct(Math.max(...p.holdings.map((h: any) => Number(h.dv01_contribution))))} /></div>)}</Async>
      </Panel>
      <Panel title="Market Snapshot" className="col-span-5"><Async s={curve}>{(c: any) => (
        <table className="w-full font-mono text-xs"><thead className="text-slate-500"><tr><td>TENOR</td><td className="text-right">ZERO</td><td className="text-right">SPOT</td><td className="text-right">1Y FWD</td></tr></thead>
          <tbody>{c.grid.filter((_: any, i: number) => [1, 2, 5, 10, 12, 14].includes(i)).map((r: any) => <tr key={r.t} className="border-t border-white/5"><td className="py-1 text-amber">{r.t}Y</td>
            <td className="text-right">{pct(r.zero)}</td><td className="text-right">{pct(r.spot)}</td><td className="text-right">{pct(r.forward_1y)}</td></tr>)}</tbody></table>)}</Async></Panel>
      <Panel title="Recent Pricing Activity" className="col-span-7">
        <div className="font-mono text-xs space-y-1 max-h-40 overflow-auto">{log.length ? log.map((l: any, i: number) => <div key={i} className="flex justify-between border-b border-white/5 py-0.5"><span className="text-slate-500">{l.time}</span><span className="text-amber">{l.id}</span><span>{l.msg}</span></div>) : <span className="text-slate-500">No activity yet — open the Pricing Workbench (F3).</span>}</div>
      </Panel>
    </div>
  );
}

/* 2 ─ Bond Explorer */
export function BondExplorer({ bonds }: any) {
  const [q, setQ] = useState(""); const [type, setType] = useState(""); const [cmp, setCmp] = useState<string[]>([]);
  const rows = bonds.filter((b: any) => b.bond_id.toLowerCase().includes(q.toLowerCase()) && (!type || b.bond_type === type));
  const toggle = (id: string) => setCmp((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c.slice(-1), id]));
  const sel = bonds.filter((b: any) => cmp.includes(b.bond_id));
  const fields = ["bond_type", "face_value", "coupon_rate", "currency", "issue_date", "maturity_date", "coupon_frequency", "portfolio"];
  return (
    <div className="grid grid-cols-12 gap-3 h-full">
      <Panel title="Advanced Search" className="col-span-5" right={`${rows.length} matches`}>
        <div className="flex gap-2 mb-3"><Input value={q} onChange={(e: any) => setQ(e.target.value)} placeholder="ID…" /><Select value={type} onChange={(e: any) => setType(e.target.value)}><option value="">all types</option><option>fixed</option><option>zero</option><option>floating</option></Select></div>
        {rows.map((b: any) => <button key={b.bond_id} onClick={() => toggle(b.bond_id)} className={`w-full flex justify-between font-mono text-xs px-2 py-1.5 rounded border-b border-white/5 hover:bg-white/5 ${cmp.includes(b.bond_id) ? "bg-amber/10 text-amber" : ""}`}>
          <span>{b.bond_id}</span><span className="text-slate-400">{b.bond_type} · {pct(b.coupon_rate)} · {b.maturity_date}</span></button>)}
      </Panel>
      <Panel title="Comparison Workspace" className="col-span-7" right="select up to 2">
        {sel.length ? <table className="w-full font-mono text-xs"><thead><tr><td />{sel.map((b: any) => <td key={b.bond_id} className="text-amber text-right pb-2">{b.bond_id}</td>)}</tr></thead>
          <tbody>{fields.map((k) => <tr key={k} className="border-t border-white/5"><td className="py-1 text-slate-500 uppercase">{k.replace("_", " ")}</td>{sel.map((b: any) => <td key={b.bond_id} className="text-right">{String(b[k] ?? "—")}</td>)}</tr>)}</tbody></table>
          : <span className="font-mono text-xs text-slate-500">Select bonds to build a profile or side-by-side comparison.</span>}
      </Panel>
    </div>
  );
}

/* 3 ─ Pricing Workbench */
export function PricingWorkbench({ bonds, note }: any) {
  const [id, setId] = useState(bonds[0]?.bond_id); const [y, setY] = useState("0.05");
  const b = bonds.find((x: any) => x.bond_id === id);
  const v = useAsync(async () => { const r = await call("/pricing", priceReq(b, y)); note(id, `clean ${f(r.clean_price)} @ ${pct(y)}`); return r; }, [id, y]);
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min">
      <Panel title="Valuation Inspector" className="col-span-4" right={<span className="flex gap-2"><BondPick bonds={bonds} id={id} set={setId} /><Input value={y} onChange={(e: any) => setY(e.target.value)} /></span>}>
        <Async s={v}>{(r: any) => <div className="grid grid-cols-2 gap-4"><Stat label="Clean" value={f(r.clean_price)} /><Stat label="Dirty" value={f(r.dirty_price)} /><Stat label="Accrued" value={f(r.accrued_interest, 4)} />
          <Stat label="Mod. dur." value={f(r.duration, 4)} /><Stat label="Convexity" value={f(r.convexity, 3)} /><Stat label="DV01" value={f(r.dv01, 4)} /></div>}</Async>
      </Panel>
      <Panel title="Cash Flow Visualization" className="col-span-8"><Async s={v}>{(r: any) => <ResponsiveContainer {...chart(200)}>
        <BarChart data={r.cashflows.map((c: any) => ({ d: c.date.slice(0, 7), interest: Number(c.interest), principal: Number(c.principal) }))}>
          <Grid /><XAxis dataKey="d" {...axis} /><YAxis {...axis} /><Tooltip {...tip} /><Bar dataKey="interest" stackId="a" fill={C.cyan} /><Bar dataKey="principal" stackId="a" fill={C.amber} /></BarChart></ResponsiveContainer>}</Async></Panel>
      <Panel title="Discount Factor Explorer" className="col-span-6"><Async s={v}>{(r: any) => <ResponsiveContainer {...chart(180)}>
        <LineChart data={r.discount_factors.map((d: any) => ({ k: Number(d.t_periods), df: Number(d.df) }))}><Grid /><XAxis dataKey="k" {...axis} /><YAxis {...axis} domain={["auto", 1]} /><Tooltip {...tip} /><Line dataKey="df" stroke={C.vio} dot={false} strokeWidth={2} /></LineChart></ResponsiveContainer>}</Async></Panel>
      <Panel title="Explainable Pricing Breakdown" className="col-span-6"><Async s={v}>{(r: any) => <ol className="font-mono text-[11px] text-slate-300 space-y-2 list-decimal pl-4 break-all">{r.calculation_steps.map((s: string, i: number) => <li key={i}>{s}</li>)}</ol>}</Async></Panel>
    </div>
  );
}

/* 4 ─ Yield Curve Studio */
export function CurveStudio() {
  const [view, setView] = useState("spot"); const [shift, setShift] = useState(0);
  const c = useAsync(() => call("/yieldcurve", curveReq));
  const key: any = { zero: "zero", spot: "spot", forward: "forward_1y", df: "df" };
  const data = (c.data?.grid ?? []).map((r: any) => {
    const t = Number(r.t), base = Number(r[key[view]]), s = shift / 10000;
    return { t, base: view === "df" ? base : base * 100, shifted: view === "df" ? Math.exp(-(Number(r.zero) + s) * t) : (base + s) * 100 };
  });
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min">
      <Panel title="Interactive Curve Builder" className="col-span-3">
        <div className="font-mono text-[10px] text-slate-500 mb-2">PAR QUOTES (bootstrapped)</div>
        {PAR.map((p) => <div key={p.maturity_years} className="flex justify-between font-mono text-xs border-b border-white/5 py-1"><span className="text-amber">{p.maturity_years}Y</span><span>{pct(p.par_rate)}</span></div>)}
      </Panel>
      <Panel title={`${view.toUpperCase()} curve · scenario overlay`} className="col-span-9" right={<span className="flex gap-2 items-center">
        {Object.keys(key).map((k) => <button key={k} onClick={() => setView(k)} className={`px-2 py-0.5 rounded font-mono text-[11px] ${view === k ? "bg-amber text-black" : "bg-white/5"}`}>{k}</button>)}
        <input type="range" min={-200} max={200} step={25} value={shift} onChange={(e) => setShift(+e.target.value)} /><span className="font-mono w-16">{shift > 0 ? "+" : ""}{shift}bp</span></span>}>
        <Async s={c}>{() => <ResponsiveContainer {...chart(330)}><LineChart data={data}><Grid /><XAxis dataKey="t" {...axis} unit="y" /><YAxis {...axis} domain={["auto", "auto"]} /><Tooltip {...tip} /><Legend />
          <Line dataKey="base" name="Base" stroke={C.amber} strokeWidth={2.5} dot={false} /><Line dataKey="shifted" name="Scenario" stroke={C.cyan} strokeDasharray="5 4" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer>}</Async>
      </Panel>
    </div>
  );
}

/* 5 ─ Risk Intelligence Center */
export function RiskCenter({ bonds }: any) {
  const [id, setId] = useState(bonds[1]?.bond_id ?? bonds[0]?.bond_id); const b = bonds.find((x: any) => x.bond_id === id);
  const r = useAsync(() => call("/risk", { bond: b, settlement_date: SETTLE, par_quotes: PAR }), [id]);
  const p = useAsync(() => call("/pricing", priceReq(b, "0.045")), [id]);
  const shocks = [-200, -100, -50, 0, 50, 100, 200];
  const yp = useAsync(async () => Promise.all(shocks.map((s) => call("/pricing", priceReq(b, String(0.045 + s / 10000))))), [id]);
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min">
      <Panel title="Duration · Convexity · DV01" className="col-span-4" right={<BondPick bonds={bonds} id={id} set={setId} />}>
        <Async s={p}>{(v: any) => <div className="space-y-4"><Stat label="Macaulay" value={f(v.macaulay_duration, 4)} /><Stat label="Modified" value={f(v.duration, 4)} /><Stat label="Convexity" value={f(v.convexity, 3)} /><Stat label="DV01" value={f(v.dv01, 4)} sub="per 1bp" /></div>}</Async>
      </Panel>
      <Panel title="Key Rate Duration" className="col-span-8" right={<Async s={r}>{(d: any) => `Σ KRD ${f(d.sum_krd, 3)}`}</Async>}><Async s={r}>{(d: any) =>
        <ResponsiveContainer {...chart(230)}><BarChart data={Object.entries(d.krd).map(([t, v]: any) => ({ t: t + "y", krd: Number(v) }))}><Grid /><XAxis dataKey="t" {...axis} /><YAxis {...axis} /><Tooltip {...tip} />
          <Bar dataKey="krd" radius={[3, 3, 0, 0]}>{Object.keys(d.krd).map((k, i) => <Cell key={k} fill={i % 2 ? C.cyan : C.amber} />)}</Bar></BarChart></ResponsiveContainer>}</Async></Panel>
      <Panel title="Price–Yield Relationship" className="col-span-12"><Async s={yp}>{(rows: any[]) =>
        <ResponsiveContainer {...chart(200)}><LineChart data={rows.map((v, i) => ({ shock: `${shocks[i]}bp`, clean: Number(v.clean_price) }))}><Grid /><XAxis dataKey="shock" {...axis} /><YAxis {...axis} domain={["auto", "auto"]} /><Tooltip {...tip} /><Line dataKey="clean" stroke={C.up} strokeWidth={2.5} /></LineChart></ResponsiveContainer>}</Async></Panel>
    </div>
  );
}

/* 6 ─ Scenario Laboratory */
const SCN = ["bull", "bear", "steepening", "flattening", "parallel"];
export function ScenarioLab({ bonds }: any) {
  const [id, setId] = useState(bonds[1]?.bond_id ?? bonds[0]?.bond_id); const [bp, setBp] = useState(100); const b = bonds.find((x: any) => x.bond_id === id);
  const s = useAsync(() => Promise.all(SCN.map((n) => call("/scenario", { bond: b, settlement_date: SETTLE, par_quotes: PAR, scenario: n, bp: String(bp) }))), [id, bp]);
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min">
      <Panel title="Scenario Laboratory" className="col-span-12" right={<span className="flex gap-3 items-center"><BondPick bonds={bonds} id={id} set={setId} /><input type="range" min={25} max={300} step={25} value={bp} onChange={(e) => setBp(+e.target.value)} /><span className="font-mono">{bp}bp</span></span>}>
        <Async s={s}>{(rows: any[]) => <div className="grid grid-cols-12 gap-4">
          <div className="col-span-7"><ResponsiveContainer {...chart(260)}><BarChart data={rows.map((r) => ({ n: r.scenario, pct: Number(r.pct_change) }))}><Grid /><XAxis dataKey="n" {...axis} /><YAxis {...axis} unit="%" /><Tooltip {...tip} />
            <Bar dataKey="pct" radius={[3, 3, 0, 0]}>{rows.map((r) => <Cell key={r.scenario} fill={Number(r.pct_change) >= 0 ? C.up : C.dn} />)}</Bar></BarChart></ResponsiveContainer></div>
          <table className="col-span-5 font-mono text-xs self-start"><thead className="text-slate-500"><tr><td>SCENARIO</td><td className="text-right">PRICE</td><td className="text-right">Δ%</td><td className="text-right">P&L</td></tr></thead>
            <tbody>{rows.map((r) => <tr key={r.scenario} className="border-t border-white/5"><td className="py-1 text-amber">{r.scenario}</td><td className="text-right">{f(r.scenario_price)}</td>
              <td className={`text-right ${Number(r.pct_change) >= 0 ? "text-up" : "text-dn"}`}>{f(r.pct_change, 2)}</td><td className="text-right">{f(r.pnl)}</td></tr>)}</tbody></table></div>}</Async>
      </Panel>
    </div>
  );
}

/* 7 ─ Portfolio Analytics Hub */
export function PortfolioHub({ bonds }: any) {
  const hs = holdings(bonds);
  const p = useAsync(() => call("/portfolio", { settlement_date: SETTLE, holdings: hs }), [bonds.length]);
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min"><Async s={p}>{(d: any) => { const rows = d.holdings.map((h: any, i: number) => ({ id: h.bond_id, w: Number(h.weight) * 100, risk: Number(h.dv01_contribution) * 100, ytm: Number(hs[i].ytm) * 100, mv: Number(h.market_value), tag: bonds[i].portfolio ?? "—" }));
      const expo: any = {}; rows.forEach((r: any) => (expo[r.tag] = (expo[r.tag] ?? 0) + r.mv));
      return (<>
        <Panel title="Holdings" className="col-span-5"><table className="w-full font-mono text-xs"><thead className="text-slate-500"><tr><td>ID</td><td className="text-right">MV</td><td className="text-right">W%</td><td className="text-right">YTM</td></tr></thead>
          <tbody>{rows.map((r: any) => <tr key={r.id} className="border-t border-white/5"><td className="py-1 text-amber">{r.id}</td><td className="text-right">{f(r.mv, 0)}</td><td className="text-right">{f(r.w, 1)}</td><td className="text-right">{f(r.ytm, 2)}%</td></tr>)}</tbody></table></Panel>
        <Panel title="Yield Distribution" className="col-span-7"><ResponsiveContainer {...chart(180)}><BarChart data={rows}><Grid /><XAxis dataKey="id" {...axis} /><YAxis {...axis} unit="%" domain={[0, "auto"]} /><Tooltip {...tip} /><Bar dataKey="ytm" fill={C.cyan} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></Panel>
        <Panel title="Exposure Breakdown" className="col-span-5"><ResponsiveContainer {...chart(200)}><BarChart layout="vertical" data={Object.entries(expo).map(([k, v]) => ({ k, v }))}><XAxis type="number" {...axis} /><YAxis type="category" dataKey="k" {...axis} width={70} /><Tooltip {...tip} /><Bar dataKey="v" fill={C.amber} radius={[0, 3, 3, 0]} /></BarChart></ResponsiveContainer></Panel>
        <Panel title="Risk Contribution vs Weight" className="col-span-7"><ResponsiveContainer {...chart(200)}><BarChart data={rows}><Grid /><XAxis dataKey="id" {...axis} /><YAxis {...axis} unit="%" /><Tooltip {...tip} /><Legend /><Bar dataKey="w" name="Weight" fill={C.axis} /><Bar dataKey="risk" name="DV01 share" fill={C.dn} /></BarChart></ResponsiveContainer></Panel></>); }}</Async></div>
  );
}

/* 8 ─ Performance Observatory */
export function Observatory() {
  const [n, setN] = useState(1000);
  const s = useAsync(() => call(`/benchmark?n=${n}`), [n]);
  return (
    <div className="grid grid-cols-12 gap-3 h-full auto-rows-min">
      <Panel title="Performance Observatory" className="col-span-12" right={<Select value={n} onChange={(e: any) => setN(+e.target.value)}>{[10, 100, 1000, 10000].map((x) => <option key={x}>{x}</option>)}</Select>}>
        <Async s={s}>{(d: any) => { const v = d.vectorized[String(n)]; const lat = [{ path: "Decimal", ...d.single_call }, { path: `NumPy ×${n}`, ...v }].map((r: any) => ({ path: r.path, p50: r.p50_ms, p95: r.p95_ms, p99: r.p99_ms }));
          const pool = Object.entries(d.pool).map(([w, r]: any) => ({ w: `${w}w`, tps: r.throughput_per_s, cpu: r.cpu_utilization_pct }));
          return (<div className="grid grid-cols-12 gap-4">
            <div className="col-span-4 grid grid-cols-2 gap-4 content-start"><Stat label="Decimal" value={f(d.single_call.throughput_per_s, 0)} sub="bonds/s" /><Stat label="NumPy batch" value={f(v.throughput_bonds_per_s, 0)} sub="bonds/s" />
              <Stat label="Cache hit rate" value={`${f(d.cache.curve_df_hit_rate * 100, 1)}%`} /><Stat label="Peak batch mem" value={`${f(v.peak_mem_mb, 1)} MB`} /><Stat label="Host cores" value={d.cpu_count} sub="limits pool scaling" /></div>
            <div className="col-span-8"><div className="font-mono text-[10px] text-slate-500 mb-1">LATENCY ms · P50 / P95 / P99</div><ResponsiveContainer {...chart(170)}><BarChart data={lat}><Grid /><XAxis dataKey="path" {...axis} /><YAxis {...axis} scale="log" domain={["auto", "auto"]} /><Tooltip {...tip} /><Bar dataKey="p50" fill={C.up} /><Bar dataKey="p95" fill={C.amber} /><Bar dataKey="p99" fill={C.dn} /></BarChart></ResponsiveContainer></div>
            <div className="col-span-12"><div className="font-mono text-[10px] text-slate-500 mb-1">WORKER POOL · throughput (bonds/s)</div><ResponsiveContainer {...chart(150)}><BarChart data={pool}><Grid /><XAxis dataKey="w" {...axis} /><YAxis {...axis} /><Tooltip {...tip} /><Bar dataKey="tps" fill={C.vio} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div></div>); }}</Async>
      </Panel>
    </div>
  );
}
