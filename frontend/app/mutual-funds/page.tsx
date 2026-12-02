"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/services/api";

export default function MutualFundsPage() {
  const [query, setQuery] = useState("Parag Parikh");
  const [results, setResults] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [compareCode, setCompareCode] = useState("122639");
  const [compared, setCompared] = useState<any>(null);

  const searchMF = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.get(`/api/markets/mf/search?q=${encodeURIComponent(query)}`);
    setResults(res.data.results || []);
  };

  const loadFund = async (code: string) => {
    const res = await api.get(`/api/markets/mf/${code}`);
    setSelected(res.data);
  };

  const loadCompare = async () => {
    const res = await api.get(`/api/markets/mf/${compareCode}`);
    setCompared(res.data);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Mutual Fund Explorer (mfapi.in)</h1>
          <p className="text-xs text-slate-400">Research AMFI schemes, compare NAV returns, and plan SIPs.</p>
        </div>
        <div className="flex gap-2">
          <Link href="/sip" className="px-3 py-2 rounded-lg bg-emerald-600 text-white text-xs font-medium">
            Manage SIP / SWP Plans
          </Link>
          <Link href="/calculators" className="px-3 py-2 rounded-lg bg-slate-800 text-white text-xs font-medium">
            SIP & Lumpsum Calculator
          </Link>
        </div>
      </div>

      <form onSubmit={searchMF} className="flex gap-2 max-w-lg">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search Mutual Funds (e.g. Nifty 50, Flexi Cap, ELSS)..."
          className="flex-1 px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
        />
        <button type="submit" className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium">
          Search
        </button>
      </form>

      {results.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl divide-y divide-slate-800 max-h-64 overflow-y-auto">
          {results.map((r: any) => (
            <button
              key={r.schemeCode}
              onClick={() => loadFund(String(r.schemeCode))}
              className="w-full text-left px-4 py-2.5 text-sm hover:bg-slate-800/60 flex justify-between"
            >
              <span className="text-white">{r.schemeName}</span>
              <span className="text-xs text-slate-400">Code: {r.schemeCode}</span>
            </button>
          ))}
        </div>
      )}

      {selected && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-2 text-sm">
            <h2 className="font-semibold text-white">{selected.nav_data.scheme_name}</h2>
            <div className="text-xs text-slate-400">{selected.nav_data.fund_house} · {selected.nav_data.scheme_category}</div>
            <div className="text-lg font-bold text-emerald-400">NAV: ₹{selected.nav_data.nav} ({selected.nav_data.nav_date})</div>
            <div>1Y Return: <strong>{selected.analysis.return_1y_percent}%</strong></div>
            <div>Annualized Volatility: <strong>{selected.analysis.annualized_volatility_percent}%</strong></div>
            <div className="text-xs text-slate-400">Source: mfapi.in · Expense ratio/AUM unavailable from mfapi.in</div>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3 text-sm">
            <h3 className="font-semibold text-white">Compare With Scheme Code</h3>
            <div className="flex gap-2">
              <input value={compareCode} onChange={(e) => setCompareCode(e.target.value)} className="px-3 py-1.5 rounded bg-slate-950 border border-slate-700 text-xs text-white" />
              <button onClick={loadCompare} className="px-3 py-1.5 rounded bg-emerald-600 text-white text-xs">Compare</button>
            </div>
            {compared && (
              <div className="space-y-1 text-xs text-slate-300">
                <div className="font-semibold text-white">{compared.nav_data.scheme_name}</div>
                <div>NAV: ₹{compared.nav_data.nav} · 1Y Return: {compared.analysis.return_1y_percent}% · Vol: {compared.analysis.annualized_volatility_percent}%</div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
