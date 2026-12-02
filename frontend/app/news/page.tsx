"use client";

import { useState } from "react";
import useSWR from "swr";
import { fetcher } from "@/services/api";

export default function NewsPage() {
  const [symbol, setSymbol] = useState("NIFTY");
  const { data } = useSWR(`/api/markets/news?symbol=${encodeURIComponent(symbol)}&limit=10`, fetcher);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-white">Financial News & Market Intelligence</h1>
        <input
          value={symbol}
          onChange={(e) => setSymbol(e.target.value.toUpperCase())}
          placeholder="Filter by ticker (NIFTY, AAPL, RELIANCE.NS)..."
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
        />
      </div>

      {data?.sentiment && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-2">
          <div className="text-xs text-slate-400">AI News Sentiment (Educational — not a price prediction)</div>
          <div className="text-lg font-bold text-amber-300">
            {data.sentiment.sentiment} (Confidence: {data.sentiment.confidence})
          </div>
          <p className="text-sm text-slate-300">{data.sentiment.summary}</p>
        </div>
      )}

      <div className="space-y-3">
        {(data?.articles || []).length === 0 ? (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-sm text-slate-400">
            No external news articles returned. Configure `FINNHUB_API_KEY` or `MARKETAUX_API_KEY` in `.env` for live news feeds.
          </div>
        ) : (
          (data?.articles || []).map((a: any, idx: number) => (
            <a
              key={idx}
              href={a.url || "#"}
              target="_blank"
              rel="noreferrer"
              className="block bg-slate-900 border border-slate-800 rounded-xl p-4 hover:border-emerald-500/40"
            >
              <div className="text-xs text-slate-400">{a.source} · {a.published_at}</div>
              <div className="font-semibold text-white mt-1">{a.title}</div>
              <p className="text-xs text-slate-300 mt-1">{a.summary}</p>
            </a>
          ))
        )}
      </div>
    </div>
  );
}
