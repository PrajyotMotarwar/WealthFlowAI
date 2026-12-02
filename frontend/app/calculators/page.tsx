"use client";

import { useState } from "react";
import { api } from "@/services/api";

export default function CalculatorsPage() {
  const [monthly, setMonthly] = useState("15000");
  const [rate, setRate] = useState("12");
  const [years, setYears] = useState("10");
  const [stepUp, setStepUp] = useState("10");
  const [result, setResult] = useState<any>(null);

  const runSIP = async () => {
    const res = await api.post("/api/calculators/sip", {
      monthly_investment: monthly,
      annual_rate_percent: rate,
      years: Number(years),
    });
    setResult({ type: "SIP", data: res.data });
  };

  const runStepUpSIP = async () => {
    const res = await api.post("/api/calculators/step-up-sip", {
      monthly_investment: monthly,
      annual_rate_percent: rate,
      annual_step_up_percent: stepUp,
      years: Number(years),
    });
    setResult({ type: "Step-Up SIP", data: res.data });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Deterministic Financial Calculators</h1>
        <p className="text-xs text-slate-400">Powered by Python Decimal arithmetic (zero LLM math).</p>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-4 gap-4">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Monthly Investment (₹)</label>
          <input type="number" value={monthly} onChange={(e) => setMonthly(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm" />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Expected Return (% p.a.)</label>
          <input type="number" value={rate} onChange={(e) => setRate(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm" />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Horizon (Years)</label>
          <input type="number" value={years} onChange={(e) => setYears(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm" />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Annual Step-Up (%)</label>
          <input type="number" value={stepUp} onChange={(e) => setStepUp(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm" />
        </div>
        <div className="md:col-span-4 flex gap-3">
          <button onClick={runSIP} className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
            Calculate SIP
          </button>
          <button onClick={runStepUpSIP} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm font-medium">
            Calculate Step-Up SIP
          </button>
        </div>
      </div>

      {result && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <h2 className="text-lg font-semibold text-white">{result.type} Projection</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Total Invested</div>
              <div className="text-xl font-bold text-white">₹{Number(result.data.total_invested).toLocaleString("en-IN")}</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Estimated Returns</div>
              <div className="text-xl font-bold text-emerald-400">₹{Number(result.data.estimated_returns).toLocaleString("en-IN")}</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Future Value</div>
              <div className="text-xl font-bold text-blue-400">₹{Number(result.data.future_value).toLocaleString("en-IN")}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
