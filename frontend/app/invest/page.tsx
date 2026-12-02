"use client";

import { useState } from "react";
import useSWR from "swr";
import { api, fetcher } from "@/services/api";
import { ShieldAlert, CheckCircle2, XCircle } from "lucide-react";

export default function InvestPage() {
  const { data: orders, mutate } = useSWR("/api/orders", fetcher);
  const [symbol, setSymbol] = useState("AAPL");
  const [assetType, setAssetType] = useState("EQUITY");
  const [side, setSide] = useState("BUY");
  const [quantity, setQuantity] = useState("2");
  const [pendingApproval, setPendingApproval] = useState<any>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [error, setError] = useState("");

  const handlePropose = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setWarnings([]);
    try {
      const res = await api.post("/api/orders/propose", {
        symbol,
        asset_type: assetType,
        side,
        quantity,
        exchange_identifier: symbol.endsWith(".NS") ? "NSE" : "NASDAQ",
      });
      setPendingApproval(res.data.order);
      setWarnings(res.data.warnings || []);
      mutate();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Order proposal failed");
    }
  };

  const handleApprove = async (orderId: number) => {
    await api.post(`/api/orders/${orderId}/approve`);
    setPendingApproval(null);
    mutate();
  };

  const handleReject = async (orderId: number) => {
    await api.post(`/api/orders/${orderId}/reject`);
    setPendingApproval(null);
    mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-white">Invest & Paper Order Execution</h1>
          <p className="text-xs text-amber-300 font-medium">
            Paper Trading — Virtual Funds. Every proposed order requires your explicit approval.
          </p>
        </div>
      </div>

      {error && <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/40 text-red-300 text-sm">{error}</div>}

      <form onSubmit={handlePropose} className="bg-slate-900 border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Symbol / Scheme</label>
          <input
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
            required
          />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Asset Type</label>
          <select
            value={assetType}
            onChange={(e) => setAssetType(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
          >
            <option value="EQUITY">Equity</option>
            <option value="ETF">ETF</option>
            <option value="MUTUAL_FUND">Mutual Fund (AMFI)</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Side</label>
          <select
            value={side}
            onChange={(e) => setSide(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
          >
            <option value="BUY">BUY</option>
            <option value="SELL">SELL</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Quantity / Units</label>
          <input
            type="number"
            step="0.0001"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
            required
          />
        </div>
        <button type="submit" className="py-2 px-4 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium text-white">
          Propose Order
        </button>
      </form>

      {pendingApproval && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-amber-500/50 rounded-xl max-w-lg w-full p-6 space-y-4">
            <div className="flex items-center gap-2 text-amber-300 font-semibold">
              <ShieldAlert className="w-5 h-5" />
              <span>Human-in-the-Loop Approval Required (Paper Trading)</span>
            </div>
            <div className="text-sm space-y-1 text-slate-200 bg-slate-950 p-4 rounded-lg border border-slate-800">
              <div><strong>Action:</strong> {pendingApproval.side} {pendingApproval.quantity} {pendingApproval.symbol}</div>
              <div><strong>Exchange:</strong> {pendingApproval.exchange_identifier}</div>
              <div><strong>Original Amount:</strong> {pendingApproval.original_currency} {pendingApproval.original_amount}</div>
              <div><strong>FX Rate Used:</strong> {pendingApproval.exchange_rate_used}</div>
              <div><strong>INR Equivalent:</strong> ₹{pendingApproval.inr_equivalent}</div>
            </div>
            {warnings.length > 0 && (
              <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 space-y-1">
                {warnings.map((w, i) => <div key={i}>• {w}</div>)}
              </div>
            )}
            <div className="flex justify-end gap-3">
              <button
                onClick={() => handleReject(pendingApproval.id)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-red-600/20 border border-red-500/40 text-red-300 text-sm hover:bg-red-600/30"
              >
                <XCircle className="w-4 h-4" /> Reject
              </button>
              <button
                onClick={() => handleApprove(pendingApproval.id)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium"
              >
                <CheckCircle2 className="w-4 h-4" /> Approve & Execute Paper Trade
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-950 text-slate-400 text-xs uppercase">
            <tr>
              <th className="px-4 py-3">Symbol</th>
              <th className="px-4 py-3">Side</th>
              <th className="px-4 py-3">Qty</th>
              <th className="px-4 py-3">Orig Amount</th>
              <th className="px-4 py-3">INR Equiv</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {(orders || []).map((o: any) => (
              <tr key={o.id}>
                <td className="px-4 py-3 font-semibold text-white">{o.symbol}</td>
                <td className="px-4 py-3">{o.side}</td>
                <td className="px-4 py-3">{o.quantity}</td>
                <td className="px-4 py-3">{o.original_currency} {o.original_amount}</td>
                <td className="px-4 py-3">₹{o.inr_equivalent}</td>
                <td className="px-4 py-3">
                  <span className="px-2 py-0.5 rounded text-xs bg-slate-800 text-slate-200">{o.status}</span>
                </td>
                <td className="px-4 py-3">
                  {o.status === "PENDING_APPROVAL" && (
                    <div className="flex gap-2">
                      <button onClick={() => handleApprove(o.id)} className="text-xs text-emerald-400 hover:underline">Approve</button>
                      <button onClick={() => handleReject(o.id)} className="text-xs text-red-400 hover:underline">Reject</button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
