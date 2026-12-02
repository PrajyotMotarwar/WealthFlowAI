"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import useSWR from "swr";
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  Briefcase,
  Calculator,
  Eye,
  Globe,
  Layers,
  LayoutDashboard,
  Menu,
  Moon,
  Newspaper,
  Search,
  Settings,
  ShieldAlert,
  Sun,
  TrendingUp,
  X,
} from "lucide-react";
import { api, fetcher } from "@/services/api";

const SIDEBAR_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/markets", label: "Markets", icon: Globe },
  { href: "/stocks/RELIANCE.NS", label: "Stocks", icon: BarChart3 },
  { href: "/watchlist", label: "Watchlist", icon: Eye },
  { href: "/portfolio", label: "Portfolio", icon: Briefcase },
  { href: "/mutual-funds", label: "Mutual Funds", icon: Layers },
  { href: "/coach", label: "AI Assistant", icon: Bot },
  { href: "/news", label: "Market News", icon: Newspaper },
  { href: "/alerts", label: "Alerts", icon: Bell },
  { href: "/analysis", label: "Risk & Analysis", icon: Activity },
  { href: "/calculators", label: "Calculators", icon: Calculator },
  { href: "/invest", label: "Paper Orders", icon: TrendingUp },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);
  const [loggedIn, setLoggedIn] = useState(false);

  const { data: marketStatus } = useSWR("/api/markets/status", fetcher, {
    refreshInterval: 60000,
  });

  useEffect(() => {
    setLoggedIn(Boolean(localStorage.getItem("wf_token")));
    const savedTheme = (localStorage.getItem("wf_theme") as "dark" | "light") || "dark";
    setTheme(savedTheme);
  }, [pathname]);

  const toggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    localStorage.setItem("wf_theme", next);
  };

  const handleSearch = async (val: string) => {
    setQuery(val);
    if (val.trim().length < 2) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
    try {
      const res = await api.get(`/api/markets/search?q=${encodeURIComponent(val.trim())}`);
      setSearchResults(res.data.results || []);
    } catch {
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("wf_token");
    setLoggedIn(false);
    router.push("/login");
  };

  const isDark = theme === "dark";

  return (
    <div className={`min-h-screen flex ${isDark ? "bg-slate-950 text-slate-100" : "bg-slate-50 text-slate-900"}`}>
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-60 transform transition-transform lg:static lg:translate-x-0 border-r ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        } ${isDark ? "bg-slate-900 border-slate-800" : "bg-white border-slate-200"}`}
      >
        <div className="p-4 flex items-center justify-between border-b border-slate-800/40">
          <Link href="/" className="flex items-center gap-2 font-bold text-lg text-emerald-500">
            <TrendingUp className="w-5 h-5" />
            <span>WealthFlow AI</span>
          </Link>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden p-1">
            <X className="w-5 h-5" />
          </button>
        </div>
        <nav className="p-3 space-y-1 overflow-y-auto max-h-[calc(100vh-4rem)]">
          {SIDEBAR_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || (item.href.startsWith("/stocks") && pathname.startsWith("/stocks"));
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-emerald-500/15 text-emerald-500 border border-emerald-500/30"
                    : isDark
                    ? "text-slate-300 hover:bg-slate-800"
                    : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header
          className={`sticky top-0 z-40 border-b px-4 py-3 flex flex-wrap items-center justify-between gap-3 ${
            isDark ? "bg-slate-950/90 border-slate-800" : "bg-white/90 border-slate-200"
          } backdrop-blur`}
        >
          <div className="flex items-center gap-3 flex-1 max-w-xl relative">
            <button onClick={() => setSidebarOpen(true)} className="lg:hidden p-1.5 rounded-md border border-slate-700">
              <Menu className="w-5 h-5" />
            </button>
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                value={query}
                onChange={(e) => handleSearch(e.target.value)}
                placeholder="Search NSE/BSE/US stocks (e.g. RELIANCE, TCS, AAPL)..."
                className={`w-full pl-9 pr-3 py-1.5 rounded-lg text-sm border ${
                  isDark ? "bg-slate-900 border-slate-700 text-white" : "bg-slate-100 border-slate-300 text-slate-900"
                }`}
              />
              {(searchResults.length > 0 || searching) && (
                <div
                  className={`absolute left-0 right-0 mt-1 rounded-xl border shadow-xl z-50 max-h-80 overflow-y-auto ${
                    isDark ? "bg-slate-900 border-slate-700" : "bg-white border-slate-200"
                  }`}
                >
                  {searching && <div className="p-3 text-xs text-slate-400">Searching...</div>}
                  {searchResults.map((r) => (
                    <button
                      key={r.symbol}
                      onClick={() => {
                        setQuery("");
                        setSearchResults([]);
                        router.push(`/stocks/${encodeURIComponent(r.symbol)}`);
                      }}
                      className={`w-full text-left px-3 py-2 text-sm flex items-center justify-between border-b last:border-b-0 ${
                        isDark ? "border-slate-800 hover:bg-slate-800" : "border-slate-100 hover:bg-slate-50"
                      }`}
                    >
                      <div>
                        <div className="font-semibold">{r.symbol}</div>
                        <div className="text-xs text-slate-400">{r.name} · {r.exchange}</div>
                      </div>
                      <div className="text-right">
                        <div className="font-medium">{r.price ? `${r.currency || ""} ${r.price}` : "—"}</div>
                        {r.change_percent != null && (
                          <div className={`text-xs ${Number(r.change_percent) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                            {r.change_percent}%
                          </div>
                        )}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-500/15 text-amber-400 border border-amber-500/30">
              <ShieldAlert className="w-3.5 h-3.5" />
              Paper Trading
            </span>
            {marketStatus && (
              <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-slate-800/70 text-slate-300 border border-slate-700">
                <span className={`w-2 h-2 rounded-full ${marketStatus.nse_open ? "bg-emerald-400" : "bg-slate-500"}`} />
                NSE {marketStatus.nse_open ? "Open" : "Closed"}
              </span>
            )}
            <button
              onClick={toggleTheme}
              aria-label="Toggle Theme"
              className="p-2 rounded-lg border border-slate-700/60 hover:bg-slate-800/40"
            >
              {isDark ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-slate-700" />}
            </button>
            {loggedIn ? (
              <button onClick={handleLogout} className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 text-slate-200 hover:bg-slate-700">
                Logout
              </button>
            ) : (
              <Link href="/login" className="px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-600 text-white hover:bg-emerald-500">
                Login
              </Link>
            )}
          </div>
        </header>

        <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">{children}</main>

        <footer className="border-t border-slate-800/60 py-3 px-4 text-center text-xs text-slate-400">
          WealthFlow AI · Paper Trading — Virtual Funds · This is educational information, not investment advice.
        </footer>
      </div>
    </div>
  );
}
