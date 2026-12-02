"use client";

import { useState } from "react";
import useSWR from "swr";
import { api, fetcher } from "@/services/api";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

export default function AnalysisPage() {
  const { data: risk } = useSWR("/api/portfolio/risk", fetcher);
  const [scenarioType, setScenarioType] = useState("MARKET_SHOCK");
  const [shockPct, setShockPct] = useState("-15");
  const [target, setTarget] = useState("");
  const [simResult, setSimResult] = useState<any>(null);

  const runScenario = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post("/api/portfolio/scenario", {
      scenario_type: scenarioType,
      shock_percent: shockPct,
      target: target || null,
    });
    setSimResult(res.data);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Risk Analysis Engine & Scenario Simulator</h1>
        <p className="text-xs text-slate-400">
          {risk?.assumptions || "Historical volatility, drawdown, beta, and hypothetical stress-test simulations."}
        </p>
      </div>

      {risk && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
            {[
              ["Sharpe", risk.sharpe],
              ["Sortino", risk.sortino],
              ["Max Drawdown", `${risk.max_drawdown_percent}%`],
              ["Ann. Volatility", `${risk.annualized_volatility_percent}%`],
              ["Daily VaR 95%", `${risk.var_95_daily_percent}%`],
              ["Beta vs NIFTY", risk.beta ?? "N/A"],
            ].map(([label, val]) => (
              <div key={String(label)} className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <div className="text-xs text-slate-400">{label}</div>
                <div className="text-lg font-bold text-white mt-1">{val}</div>
              </div>
            ))}
          </div>

          {risk.drawdown_series?.length > 0 && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <h2 className="text-sm font-semibold text-white mb-3">Historical Drawdown (%)</h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={risk.drawdown_series}>
                    <XAxis dataKey="date" hide />
                    <YAxis />
                    <Tooltip />
                    <Area type="monotone" dataKey="drawdown_percent" stroke="#ef4444" fill="rgba(239,68,68,0.25)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      )}

      <form onSubmit={runScenario} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Hypothetical Stress-Test Simulation</h2>
          <p className="text-xs text-amber-300">Simulations only — not market predictions.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Scenario Type</label>
            <select value={scenarioType} onChange={(e) => setScenarioType(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white">
              <option value="MARKET_SHOCK">Broad Market Shock</option>
              <option value="SECTOR_SHOCK">Sector Shock</option>
              <option value="HOLDING_SHOCK">Single Holding Shock</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Shock (%)</label>
            <input type="number" step="0.5" value={shockPct} onChange={(e) => setShockPct(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white" />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Target Sector / Symbol</label>
            <input value={target} onChange={(e) => setTarget(e.target.value)} placeholder="e.g. Technology or AAPL" className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white" />
          </div>
          <button type="submit" className="py-2 px-4 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium text-white">
            Run Simulation
          </button>
        </div>

        {simResult && (
          <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2 text-sm">
            <div className="text-xs text-amber-300">{simResult.disclaimer}</div>
            <div>
              Before: <strong>₹{simResult.portfolio_before_inr}</strong> → After: <strong>₹{simResult.portfolio_after_inr}</strong>{" "}
              (<span className="text-red-400">₹{simResult.estimated_impact_inr} / {simResult.estimated_impact_percent}%</span>)
            </div>
          </div>
        )}
      </form>
    </div>
  );
}
