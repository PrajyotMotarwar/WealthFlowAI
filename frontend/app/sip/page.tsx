"use client";

import { useState } from "react";
import useSWR from "swr";
import { api, fetcher } from "@/services/api";

export default function SIPPage() {
  const { data: plans, mutate } = useSWR("/api/orders/sip-plans", fetcher);
  const [planType, setPlanType] = useState("SIP");
  const [symbol, setSymbol] = useState("119551");
  const [assetType, setAssetType] = useState("MUTUAL_FUND");
  const [amountInr, setAmountInr] = useState("10000");
  const [stepUp, setStepUp] = useState("10");
  const [frequency, setFrequency] = useState("MONTHLY");
  const [statusMsg, setStatusMsg] = useState("");

  const createPlan = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/api/orders/sip-plans", {
      plan_type: planType,
      symbol,
      asset_type: assetType,
      scheme_code: assetType === "MUTUAL_FUND" ? symbol : null,
      amount_inr: amountInr,
      step_up_percent: stepUp,
      frequency,
    });
    mutate();
  };

  const togglePlan = async (id: number) => {
    await api.post(`/api/orders/sip-plans/${id}/toggle`);
    mutate();
  };

  const runDueNow = async () => {
    const res = await api.post("/api/orders/sip-plans/run-due");
    setStatusMsg(`Executed ${res.data.executed_installments} due installment(s).`);
    mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Automated SIP & SWP Plans</h1>
          <p className="text-xs text-amber-300">Paper Trading — Virtual Funds (Daily scheduler runs at 10:00 AM)</p>
        </div>
        <button onClick={runDueNow} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm font-medium">
          Run Due Plans Now
        </button>
      </div>

      {statusMsg && <div className="p-3 rounded-lg bg-emerald-500/15 text-emerald-300 text-sm">{statusMsg}</div>}

      <form onSubmit={createPlan} className="bg-slate-900 border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Type</label>
          <select value={planType} onChange={(e) => setPlanType(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm">
            <option value="SIP">SIP (Buy)</option>
            <option value="SWP">SWP (Withdraw)</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Symbol / Scheme</label>
          <input value={symbol} onChange={(e) => setSymbol(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm" required />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Asset</label>
          <select value={assetType} onChange={(e) => setAssetType(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm">
            <option value="MUTUAL_FUND">Mutual Fund</option>
            <option value="EQUITY">Equity / ETF</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Amount (INR)</label>
          <input type="number" value={amountInr} onChange={(e) => setAmountInr(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm" required />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Frequency</label>
          <select value={frequency} onChange={(e) => setFrequency(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm">
            <option value="MONTHLY">Monthly</option>
            <option value="WEEKLY">Weekly</option>
            <option value="DAILY">Daily</option>
          </select>
        </div>
        <button type="submit" className="py-2 px-4 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
          Create Plan
        </button>
      </form>

      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-950 text-slate-400 text-xs uppercase">
            <tr>
              <th className="px-4 py-3">Plan</th>
              <th className="px-4 py-3">Symbol</th>
              <th className="px-4 py-3">Amount (INR)</th>
              <th className="px-4 py-3">Frequency</th>
              <th className="px-4 py-3">Next Run</th>
              <th className="px-4 py-3">Executed</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {(plans || []).map((p: any) => (
              <tr key={p.id}>
                <td className="px-4 py-3 font-semibold">{p.plan_type}</td>
                <td className="px-4 py-3">{p.symbol}</td>
                <td className="px-4 py-3">₹{p.amount_inr}</td>
                <td className="px-4 py-3">{p.frequency}</td>
                <td className="px-4 py-3">{p.next_run_date}</td>
                <td className="px-4 py-3">{p.total_installments_executed}</td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => togglePlan(p.id)}
                    className={`px-2.5 py-1 rounded text-xs font-medium ${p.is_active ? "bg-emerald-500/20 text-emerald-300" : "bg-slate-800 text-slate-400"}`}
                  >
                    {p.is_active ? "Active" : "Paused"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
