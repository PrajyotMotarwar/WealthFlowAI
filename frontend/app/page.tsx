"use client";

import useSWR from "swr";
import Link from "next/link";
import { api, fetcher } from "@/services/api";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";
import { Bell, ArrowUpRight, Wallet, ShieldCheck, TrendingUp, Bot } from "lucide-react";

const COLORS = ["#10b981", "#3b82f6", "#f59e0b", "#8b5cf6", "#ec4899"];

export default function DashboardPage() {
  const { data: overview } = useSWR("/api/markets/overview", fetcher, { refreshInterval: 120000 });
  const { data: summary, error: portError } = useSWR("/api/portfolio/summary", fetcher);
  const { data: watchlists } = useSWR("/api/watchlists", fetcher);
  const { data: notifications, mutate: mutateNotifs } = useSWR("/api/portfolio/notifications", fetcher);
  const { data: newsData } = useSWR("/api/markets/news?symbol=NIFTY&limit=4", fetcher);

  const markRead = async (id: number) => {
    await api.post(`/api/portfolio/notifications/${id}/read`);
    mutateNotifs();
  };

  const val = summary?.valuation;
  const alloc = summary?.allocation;
  const pieData = (alloc?.by_asset_type || []).map((x: any) => ({
    name: x.name,
    value: Number(x.value_inr),
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Market & Portfolio Dashboard</h1>
          <p className="text-xs text-amber-400">Paper Trading — Virtual Funds · Delayed market quotes labeled by source</p>
        </div>
        <div className="flex gap-2">
          <Link href="/invest" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium">
            Propose Paper Trade
          </Link>
          <Link href="/coach" className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-sm font-medium inline-flex items-center gap-1.5">
            <Bot className="w-4 h-4 text-emerald-400" /> AI Assistant
          </Link>
        </div>
      </div>

      {/* Indian Market Indices */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {(overview?.indices || [
          { label: "NIFTY 50", symbol: "^NSEI" },
          { label: "SENSEX", symbol: "^BSESN" },
          { label: "NIFTY BANK", symbol: "^NSEBANK" },
        ]).map((idx: any) => (
          <Link
            key={idx.symbol}
            href={`/stocks/${encodeURIComponent(idx.symbol)}`}
            className="bg-slate-900 border border-slate-800 rounded-xl p-4 hover:border-emerald-500/40 transition"
          >
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>{idx.label}</span>
              <span>{idx.provider ? `${idx.provider} (delayed)` : "Loading..."}</span>
            </div>
            <div className="text-xl font-bold text-white mt-1">
              {idx.price ? Number(idx.price).toLocaleString("en-IN") : "—"}
            </div>
            <div className={`text-xs mt-1 font-medium ${Number(idx.change_percent || 0) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
              {idx.change_percent != null ? `${idx.change_percent}%` : "Unavailable"}
            </div>
          </Link>
        ))}
      </div>

      {/* Portfolio Overview Cards */}
      {portError ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-semibold text-white">Sign in to track your portfolio & watchlists</h2>
            <p className="text-xs text-slate-400 mt-1">Use the demo account (demo@wealthflow.local / demo1234) or register.</p>
          </div>
          <Link href="/login" className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium">
            Sign In
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between text-slate-400 text-sm">
              <span>Total Portfolio (INR)</span>
              <Wallet className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-2">
              ₹{val ? Number(val.total_value_inr).toLocaleString("en-IN") : "—"}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between text-slate-400 text-sm">
              <span>Virtual Cash</span>
              <ShieldCheck className="w-4 h-4 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-2">
              ₹{val ? Number(val.virtual_cash_inr).toLocaleString("en-IN") : "—"}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between text-slate-400 text-sm">
              <span>Unrealized P&L</span>
              <ArrowUpRight className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-emerald-400 mt-2">
              ₹{val ? Number(val.total_unrealized_pnl_inr).toLocaleString("en-IN") : "—"}
            </div>
          </div>
        </div>
      )}

      {/* Movers + Watchlist Preview */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-white flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-emerald-400" /> Market Movers (NSE)
            </h2>
            <Link href="/markets" className="text-xs text-emerald-400 hover:underline">View all</Link>
          </div>
          <div className="space-y-2 text-sm">
            {(overview?.top_gainers || []).slice(0, 4).map((m: any) => (
              <Link key={m.symbol} href={`/stocks/${encodeURIComponent(m.symbol)}`} className="flex justify-between p-2 rounded-lg bg-slate-950 hover:bg-slate-800/60">
                <span className="font-medium text-white">{m.symbol}</span>
                <span className="text-emerald-400">₹{m.price} ({m.change_percent}%)</span>
              </Link>
            ))}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-white">Watchlist Preview</h2>
            <Link href="/watchlist" className="text-xs text-emerald-400 hover:underline">Manage</Link>
          </div>
          <div className="space-y-2 text-sm">
            {(watchlists?.[0]?.items || []).slice(0, 4).map((item: any) => (
              <Link key={item.id} href={`/stocks/${encodeURIComponent(item.symbol)}`} className="flex justify-between p-2 rounded-lg bg-slate-950 hover:bg-slate-800/60">
                <span className="font-medium text-white">{item.symbol}</span>
                <span className={Number(item.change_percent || 0) >= 0 ? "text-emerald-400" : "text-red-400"}>
                  {item.price ? `${item.currency} ${item.price} (${item.change_percent}%)` : "—"}
                </span>
              </Link>
            ))}
          </div>
        </div>
      </div>

      {/* Allocation + Notifications + News */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {pieData.length > 0 && (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <h2 className="text-lg font-semibold text-white mb-4">Asset Allocation (INR)</h2>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                    {pieData.map((_: any, i: number) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center gap-2 text-lg font-semibold text-white">
            <Bell className="w-5 h-5 text-amber-400" />
            <h2>Alerts & AI Insights</h2>
          </div>
          <div className="space-y-2 max-h-56 overflow-y-auto">
            {(notifications || []).map((n: any) => (
              <div key={n.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                <div className="flex justify-between font-semibold text-white">
                  <span>{n.title}</span>
                  {!n.is_read && (
                    <button onClick={() => markRead(n.id)} className="text-emerald-400 hover:underline">Mark read</button>
                  )}
                </div>
                <p className="text-slate-300 mt-1">{n.message}</p>
              </div>
            ))}
            {newsData?.sentiment && (
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-300">
                <strong>Market Sentiment:</strong> {newsData.sentiment.sentiment} — {newsData.sentiment.summary}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
