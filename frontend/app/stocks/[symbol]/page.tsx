"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import TradingChart, { IndicatorPoint, OHLCBar } from "@/components/TradingChart";
import { BookmarkPlus, Bot } from "lucide-react";

const TIMEFRAMES = ["1d", "5d", "1mo", "3mo", "6mo", "1y", "5y", "max"];

export default function StockDetailPage() {
  const params = useParams();
  const rawSymbol = decodeURIComponent(String(params.symbol || "RELIANCE.NS"));

  const [period, setPeriod] = useState("6mo");
  const [chartType, setChartType] = useState<"candlestick" | "line" | "area">("candlestick");
  const [showSMA, setShowSMA] = useState(true);
  const [showEMA, setShowEMA] = useState(false);
  const [showBB, setShowBB] = useState(false);

  const [quote, setQuote] = useState<any>(null);
  const [bars, setBars] = useState<OHLCBar[]>([]);
  const [indicators, setIndicators] = useState<IndicatorPoint[]>([]);
  const [techSummary, setTechSummary] = useState<any>(null);
  const [fundamentals, setFundamentals] = useState<any>(null);
  const [statements, setStatements] = useState<any>(null);
  const [stmtTab, setStmtTab] = useState<"income_statement" | "balance_sheet" | "cash_flow">("income_statement");
  const [aiReport, setAiReport] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [qRes, hRes, iRes, sRes] = await Promise.all([
          api.get(`/api/markets/quote/${encodeURIComponent(rawSymbol)}`),
          api.get(`/api/markets/history/${encodeURIComponent(rawSymbol)}?period=${period}`),
          api.get(`/api/markets/intelligence/${encodeURIComponent(rawSymbol)}`),
          api.get(`/api/markets/statements/${encodeURIComponent(rawSymbol)}`),
        ]);
        setQuote(qRes.data);
        setBars(hRes.data.bars || []);
        setTechSummary(iRes.data.technicals);
        setIndicators(iRes.data.technicals?.series || []);
        setFundamentals(iRes.data.fundamentals_raw);
        setStatements(sRes.data);
      } catch {
        // handled via empty states
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [rawSymbol, period]);

  const addToWatchlist = async () => {
    try {
      const wls = await api.get("/api/watchlists");
      const firstId = wls.data?.[0]?.id;
      if (firstId) {
        await api.post(`/api/watchlists/${firstId}/items`, { symbol: rawSymbol, exchange: quote?.exchange || "NSE" });
        setMsg(`Added ${rawSymbol} to watchlist.`);
      }
    } catch {
      setMsg("Sign in to add stocks to your watchlist.");
    }
  };

  const runAnalysis = async () => {
    const res = await api.get(`/api/markets/report/${encodeURIComponent(rawSymbol)}`);
    setAiReport(res.data);
  };

  const stmtRows = statements?.[stmtTab] || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            {fundamentals?.company_name || rawSymbol} <span className="text-slate-400 text-lg">({rawSymbol})</span>
          </h1>
          <div className="text-xs text-slate-400 mt-1">
            {quote?.exchange} · Source: {quote?.provider || "yfinance"} {quote?.is_delayed ? "(Delayed)" : ""} · Updated: {quote?.last_updated || "—"}
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={addToWatchlist} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-white">
            <BookmarkPlus className="w-4 h-4 text-emerald-400" /> Add to Watchlist
          </button>
          <button onClick={runAnalysis} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white">
            <Bot className="w-4 h-4" /> AI Stock Analysis
          </button>
        </div>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-500/15 text-emerald-300 text-xs">{msg}</div>}

      {quote && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Latest Price</div>
            <div className="text-xl font-bold text-white mt-1">{quote.currency} {quote.price}</div>
            <div className={`text-xs ${Number(quote.change_percent) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
              {quote.change} ({quote.change_percent}%)
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">52W High / Low</div>
            <div className="text-sm font-semibold text-white mt-1">
              {quote.fifty_two_week_high ?? "N/A"} / {quote.fifty_two_week_low ?? "N/A"}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Volume</div>
            <div className="text-sm font-semibold text-white mt-1">{quote.volume ? quote.volume.toLocaleString() : "N/A"}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">P/E · P/B</div>
            <div className="text-sm font-semibold text-white mt-1">
              {fundamentals?.pe_ratio?.toFixed?.(2) ?? "N/A"} · {fundamentals?.pb_ratio?.toFixed?.(2) ?? "N/A"}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">RSI(14) · Bias</div>
            <div className="text-sm font-semibold text-emerald-400 mt-1">
              {techSummary?.rsi_14 ?? "—"} · {techSummary?.technical_bias ?? "—"}
            </div>
          </div>
        </div>
      )}

      {/* Chart Controls */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf}
                onClick={() => setPeriod(tf)}
                className={`px-2.5 py-1 rounded text-xs font-medium ${period === tf ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300"}`}
              >
                {tf.toUpperCase()}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            {(["candlestick", "line", "area"] as const).map((ct) => (
              <button
                key={ct}
                onClick={() => setChartType(ct)}
                className={`px-2.5 py-1 rounded capitalize ${chartType === ct ? "bg-blue-600 text-white" : "bg-slate-800 text-slate-300"}`}
              >
                {ct}
              </button>
            ))}
            <label className="inline-flex items-center gap-1 px-2 py-1 bg-slate-800 rounded cursor-pointer">
              <input type="checkbox" checked={showSMA} onChange={(e) => setShowSMA(e.target.checked)} /> SMA
            </label>
            <label className="inline-flex items-center gap-1 px-2 py-1 bg-slate-800 rounded cursor-pointer">
              <input type="checkbox" checked={showEMA} onChange={(e) => setShowEMA(e.target.checked)} /> EMA
            </label>
            <label className="inline-flex items-center gap-1 px-2 py-1 bg-slate-800 rounded cursor-pointer">
              <input type="checkbox" checked={showBB} onChange={(e) => setShowBB(e.target.checked)} /> BB
            </label>
          </div>
        </div>

        {loading ? (
          <div className="h-[380px] rounded-lg bg-slate-950 animate-pulse flex items-center justify-center text-xs text-slate-500">
            Loading chart data...
          </div>
        ) : bars.length > 0 ? (
          <TradingChart bars={bars} chartType={chartType} indicators={indicators} showSMA={showSMA} showEMA={showEMA} showBB={showBB} />
        ) : (
          <div className="p-8 text-center text-sm text-slate-400">Historical bars unavailable for {rawSymbol}.</div>
        )}
      </div>

      {aiReport && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-xl p-5 space-y-3 text-sm">
          <h2 className="text-lg font-semibold text-white">Structured AI Research Report</h2>
          <p className="text-slate-300 text-xs">{aiReport.company_overview?.description}</p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30"><strong>Bullish:</strong> {aiReport.scenarios?.bullish}</div>
            <div className="p-3 rounded-lg bg-slate-800 border border-slate-700"><strong>Neutral:</strong> {aiReport.scenarios?.neutral}</div>
            <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30"><strong>Bearish:</strong> {aiReport.scenarios?.bearish}</div>
          </div>
          <div className="text-xs text-amber-300">{aiReport.disclaimer}</div>
        </div>
      )}

      {/* Financial Statements */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold text-white">Financial Statements</h2>
          <div className="flex gap-2 text-xs">
            {[
              ["income_statement", "Income Statement"],
              ["balance_sheet", "Balance Sheet"],
              ["cash_flow", "Cash Flow"],
            ].map(([k, label]) => (
              <button
                key={k}
                onClick={() => setStmtTab(k as any)}
                className={`px-3 py-1.5 rounded ${stmtTab === k ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300"}`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        {stmtRows.length === 0 ? (
          <p className="text-xs text-slate-400">Financial statement data unavailable for this symbol.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-950 text-slate-400">
                <tr>
                  {Object.keys(stmtRows[0]).map((col) => (
                    <th key={col} className="px-3 py-2">{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {stmtRows.slice(0, 12).map((row: any, i: number) => (
                  <tr key={i}>
                    {Object.values(row).map((val: any, j: number) => (
                      <td key={j} className="px-3 py-2">
                        {typeof val === "number" ? val.toLocaleString() : val ?? "—"}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
