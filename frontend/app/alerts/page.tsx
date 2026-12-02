"use client";

import { useState } from "react";
import useSWR from "swr";
import { api, fetcher } from "@/services/api";

export default function AlertsPage() {
  const { data: alerts, mutate } = useSWR("/api/alerts", fetcher);
  const { data: notifications, mutate: mutateNotifs } = useSWR("/api/portfolio/notifications", fetcher);
  const [symbol, setSymbol] = useState("RELIANCE.NS");
  const [alertType, setAlertType] = useState("PRICE_ABOVE");
  const [threshold, setThreshold] = useState("1300");
  const [evalMsg, setEvalMsg] = useState("");

  const createAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/api/alerts", { symbol, alert_type: alertType, threshold });
    mutate();
  };

  const evaluateNow = async () => {
    const res = await api.post("/api/alerts/evaluate");
    setEvalMsg(`Evaluated ${res.data.evaluated} alert(s); triggered ${res.data.triggered}.`);
    mutate();
    mutateNotifs();
  };

  const deleteAlert = async (id: number) => {
    await api.delete(`/api/alerts/${id}`);
    mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-white">Price & Portfolio Alerts</h1>
        <button onClick={evaluateNow} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm font-medium text-white">
          Evaluate Alerts Now
        </button>
      </div>

      {evalMsg && <div className="p-3 rounded-lg bg-emerald-500/15 text-emerald-300 text-sm">{evalMsg}</div>}

      <form onSubmit={createAlert} className="bg-slate-900 border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Symbol</label>
          <input value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white" required />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Condition</label>
          <select value={alertType} onChange={(e) => setAlertType(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white">
            <option value="PRICE_ABOVE">Price Above</option>
            <option value="PRICE_BELOW">Price Below</option>
            <option value="CHANGE_PCT_ABOVE">Daily Change % Above</option>
            <option value="CHANGE_PCT_BELOW">Daily Change % Below</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Threshold</label>
          <input type="number" step="0.01" value={threshold} onChange={(e) => setThreshold(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white" required />
        </div>
        <button type="submit" className="py-2 px-4 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium text-white">
          Create Alert
        </button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h2 className="font-semibold text-white">Configured Alerts</h2>
          <div className="space-y-2 text-sm">
            {(alerts || []).map((a: any) => (
              <div key={a.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-center">
                <div>
                  <div className="font-semibold text-white">{a.symbol} · {a.alert_type} {a.threshold}</div>
                  <div className="text-xs text-slate-400">{a.is_active ? "Active" : `Triggered at ${a.triggered_at}`}</div>
                </div>
                <button onClick={() => deleteAlert(a.id)} className="text-xs text-red-400 hover:underline">Delete</button>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h2 className="font-semibold text-white">Notification History</h2>
          <div className="space-y-2 max-h-72 overflow-y-auto text-xs">
            {(notifications || []).map((n: any) => (
              <div key={n.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="font-semibold text-white">{n.title}</div>
                <div className="text-slate-300 mt-1">{n.message}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
