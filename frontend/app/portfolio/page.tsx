"use client";

import useSWR from "swr";
import { useState } from "react";
import { api, fetcher } from "@/services/api";

export default function PortfolioPage() {
  const { data: summary } = useSWR("/api/portfolio/summary", fetcher);
  const { data: risk } = useSWR("/api/portfolio/risk", fetcher);
  const [optResult, setOptResult] = useState<any>(null);
  const [optError, setOptError] = useState("");

  const runOptimize = async () => {
    setOptError("");
    try {
      const res = await api.post("/api/portfolio/optimize");
      setOptResult(res.data);
    } catch (err: any) {
      setOptError(err?.response?.data?.detail || "Optimization failed");
    }
  };

  const holdings = summary?.valuation?.holdings || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Multi-Currency Portfolio & Strategy</h1>
          <p className="text-xs text-amber-300">Paper Trading — Virtual Funds</p>
        </div>
        <button onClick={runOptimize} className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
          Run PyPortfolioOpt (Max 35% Cap)
        </button>
      </div>

      {risk && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          {[
            ["Sharpe Ratio", risk.sharpe],
            ["Sortino Ratio", risk.sortino],
            ["Max Drawdown", `${risk.max_drawdown_percent}%`],
            ["Ann. Volatility", `${risk.annualized_volatility_percent}%`],
            ["Daily VaR (95%)", `${risk.var_95_daily_percent}%`],
          ].map(([label, val]) => (
            <div key={String(label)} className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <div className="text-xs text-slate-400">{label}</div>
              <div className="text-lg font-bold text-white mt-1">{val}</div>
            </div>
          ))}
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-950 text-slate-400 text-xs uppercase">
            <tr>
              <th className="px-4 py-3">Symbol</th>
              <th className="px-4 py-3">Exchange</th>
              <th className="px-4 py-3">Qty</th>
              <th className="px-4 py-3">Price (Orig)</th>
              <th className="px-4 py-3">FX to INR</th>
              <th className="px-4 py-3">Value (INR)</th>
              <th className="px-4 py-3">Unrealized P&L</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {holdings.map((h: any) => (
              <tr key={h.symbol} className="hover:bg-slate-800/40">
                <td className="px-4 py-3 font-semibold text-white">{h.symbol}</td>
                <td className="px-4 py-3 text-slate-300">{h.exchange}</td>
                <td className="px-4 py-3">{h.quantity}</td>
                <td className="px-4 py-3">{h.currency} {h.current_price_original}</td>
                <td className="px-4 py-3">{h.fx_rate_to_inr}</td>
                <td className="px-4 py-3 font-medium">₹{Number(h.market_value_inr).toLocaleString("en-IN")}</td>
                <td className={`px-4 py-3 font-medium ${Number(h.unrealized_pnl_inr) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                  ₹{h.unrealized_pnl_inr} ({h.unrealized_pnl_percent}%)
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {optError && <div className="p-3 rounded-lg bg-red-500/15 text-red-300 text-sm">{optError}</div>}

      {optResult && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <h2 className="text-lg font-semibold text-white">Optimized Weights & Rebalancing Proposals</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
            {Object.entries(optResult.optimization.weights).map(([sym, w]: any) => (
              <div key={sym} className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="text-slate-400 text-xs">{sym}</div>
                <div className="text-white font-bold">{(Number(w) * 100).toFixed(2)}%</div>
              </div>
            ))}
          </div>
          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-slate-300">Proposed Rebalancing Trades (Approval Required)</h3>
            {(optResult.rebalancing.proposals || []).map((p: any) => (
              <div key={p.symbol} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs flex justify-between">
                <span>{p.action} {p.symbol} (Current {p.current_weight_percent}% → Target {p.target_weight_percent}%)</span>
                <span className="text-amber-300">₹{p.suggested_amount_inr}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
