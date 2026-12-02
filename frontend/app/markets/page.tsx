"use client";

import { useState } from "react";
import { api } from "@/services/api";
import TradingChart, { OHLCBar } from "@/components/TradingChart";

export default function MarketsPage() {
  const [symbol, setSymbol] = useState("AAPL");
  const [quote, setQuote] = useState<any>(null);
  const [bars, setBars] = useState<OHLCBar[]>([]);
  const [intel, setIntel] = useState<any>(null);
  const [mfCode, setMfCode] = useState("119551");
  const [mfData, setMfData] = useState<any>(null);
  const [error, setError] = useState("");

  const loadMarket = async () => {
    setError("");
    try {
      const [qRes, hRes, iRes] = await Promise.all([
        api.get(`/api/markets/quote/${symbol}`),
        api.get(`/api/markets/history/${symbol}?period=6mo&interval=1d`),
        api.get(`/api/markets/intelligence/${symbol}`),
      ]);
      setQuote(qRes.data);
      setBars(hRes.data.bars || []);
      setIntel(iRes.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to load market data");
    }
  };

  const loadMF = async () => {
    setError("");
    try {
      const res = await api.get(`/api/markets/mf/${mfCode}`);
      setMfData(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to load Mutual Fund NAV");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-white">Global Markets & Intelligence</h1>
        <div className="flex gap-2">
          <input
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
            placeholder="AAPL, RELIANCE.NS..."
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
          />
          <button onClick={loadMarket} className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
            Analyze
          </button>
        </div>
      </div>

      {error && <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/40 text-red-300 text-sm">{error}</div>}

      {quote && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap gap-6 items-center">
          <div>
            <div className="text-xs text-slate-400">{quote.exchange} ({quote.provider})</div>
            <div className="text-xl font-bold text-white">{quote.symbol}</div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Price</div>
            <div className="text-xl font-bold text-emerald-400">
              {quote.currency} {quote.price}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Daily Change</div>
            <div className="text-lg font-semibold text-slate-200">{quote.change_percent}%</div>
          </div>
        </div>
      )}

      {bars.length > 0 && <TradingChart bars={bars} />}

      {intel && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
            <h3 className="font-semibold text-white">Technicals (pandas-ta)</h3>
            <p className="text-sm text-emerald-400">Bias: {intel.technicals?.technical_bias}</p>
            <p className="text-xs text-slate-400">RSI(14): {intel.technicals?.rsi_14} | EMA20: {intel.technicals?.ema_20}</p>
            <ul className="text-xs text-slate-300 list-disc list-inside">
              {(intel.technicals?.signals || []).map((s: string, idx: number) => (
                <li key={idx}>{s}</li>
              ))}
            </ul>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
            <h3 className="font-semibold text-white">Fundamentals Score</h3>
            <p className="text-sm text-blue-400">
              Score: {intel.fundamentals?.fundamental_score}/100 ({intel.fundamentals?.rating})
            </p>
            <ul className="text-xs text-slate-300 list-disc list-inside">
              {(intel.fundamentals?.reasons || []).map((r: string, idx: number) => (
                <li key={idx}>{r}</li>
              ))}
            </ul>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
            <h3 className="font-semibold text-white">News Sentiment</h3>
            <p className="text-sm text-amber-300">
              {intel.sentiment?.sentiment} (Confidence: {intel.sentiment?.confidence})
            </p>
            <p className="text-xs text-slate-300">{intel.sentiment?.summary}</p>
          </div>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
        <h2 className="text-lg font-semibold text-white">Indian Mutual Fund NAV Lookup (mfapi.in)</h2>
        <div className="flex gap-2">
          <input
            value={mfCode}
            onChange={(e) => setMfCode(e.target.value)}
            placeholder="AMFI Scheme Code (e.g. 119551)"
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
          />
          <button onClick={loadMF} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm font-medium">
            Fetch NAV
          </button>
        </div>
        {mfData && (
          <div className="text-sm text-slate-200 space-y-1">
            <div className="font-semibold">{mfData.nav_data.scheme_name}</div>
            <div>Latest NAV: ₹{mfData.nav_data.nav} ({mfData.nav_data.nav_date})</div>
            <div>1Y Return: {mfData.analysis.return_1y_percent}% | Ann. Volatility: {mfData.analysis.annualized_volatility_percent}%</div>
          </div>
        )}
      </div>
    </div>
  );
}
