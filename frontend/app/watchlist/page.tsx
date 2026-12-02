"use client";

import { useState } from "react";
import useSWR from "swr";
import Link from "next/link";
import { api, fetcher } from "@/services/api";
import { Trash2, Plus } from "lucide-react";

export default function WatchlistPage() {
  const { data: watchlists, mutate } = useSWR("/api/watchlists", fetcher);
  const [newWlName, setNewWlName] = useState("");
  const [addSymbol, setAddSymbol] = useState("INFY.NS");
  const [activeWlId, setActiveWlId] = useState<number | null>(null);

  const lists = watchlists || [];
  const selected = lists.find((w: any) => w.id === activeWlId) || lists[0];

  const createWl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWlName.trim()) return;
    const res = await api.post("/api/watchlists", { name: newWlName.trim() });
    setNewWlName("");
    setActiveWlId(res.data.id);
    mutate();
  };

  const addItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    await api.post(`/api/watchlists/${selected.id}/items`, {
      symbol: addSymbol.trim().toUpperCase(),
      exchange: addSymbol.includes(".NS") ? "NSE" : "NASDAQ",
    });
    mutate();
  };

  const removeItem = async (sym: string) => {
    if (!selected) return;
    await api.delete(`/api/watchlists/${selected.id}/items/${encodeURIComponent(sym)}`);
    mutate();
  };

  const deleteWl = async (id: number) => {
    await api.delete(`/api/watchlists/${id}`);
    setActiveWlId(null);
    mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-white">Watchlists</h1>
        <form onSubmit={createWl} className="flex gap-2">
          <input
            value={newWlName}
            onChange={(e) => setNewWlName(e.target.value)}
            placeholder="New watchlist name..."
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
          />
          <button type="submit" className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-sm font-medium inline-flex items-center gap-1">
            <Plus className="w-4 h-4" /> Create
          </button>
        </form>
      </div>

      <div className="flex flex-wrap gap-2">
        {lists.map((w: any) => (
          <div key={w.id} className="inline-flex items-center gap-1">
            <button
              onClick={() => setActiveWlId(w.id)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium ${selected?.id === w.id ? "bg-emerald-600 text-white" : "bg-slate-900 border border-slate-800 text-slate-300"}`}
            >
              {w.name} ({w.items?.length || 0})
            </button>
            {lists.length > 1 && (
              <button onClick={() => deleteWl(w.id)} className="p-1.5 text-slate-400 hover:text-red-400">
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        ))}
      </div>

      {selected && (
        <div className="space-y-4">
          <form onSubmit={addItem} className="flex gap-2 max-w-md">
            <input
              value={addSymbol}
              onChange={(e) => setAddSymbol(e.target.value.toUpperCase())}
              placeholder="Add symbol (e.g. TCS.NS, AAPL)..."
              className="flex-1 px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium">
              Add Stock
            </button>
          </form>

          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-950 text-slate-400 text-xs uppercase">
                <tr>
                  <th className="px-4 py-3">Symbol</th>
                  <th className="px-4 py-3">Exchange</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">Change</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {(selected.items || []).map((item: any) => (
                  <tr key={item.id}>
                    <td className="px-4 py-3 font-semibold text-white">
                      <Link href={`/stocks/${encodeURIComponent(item.symbol)}`} className="hover:text-emerald-400">
                        {item.symbol}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-slate-300">{item.exchange}</td>
                    <td className="px-4 py-3">{item.price ? `${item.currency} ${item.price}` : "Unavailable"}</td>
                    <td className={`px-4 py-3 ${Number(item.change_percent || 0) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {item.change_percent != null ? `${item.change} (${item.change_percent}%)` : "—"}
                    </td>
                    <td className="px-4 py-3 flex gap-3">
                      <Link href={`/stocks/${encodeURIComponent(item.symbol)}`} className="text-xs text-blue-400 hover:underline">
                        Chart
                      </Link>
                      <button onClick={() => removeItem(item.symbol)} className="text-xs text-red-400 hover:underline">
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
