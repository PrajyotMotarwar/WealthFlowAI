"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ShieldAlert, TrendingUp } from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard" },
  { href: "/markets", label: "Markets" },
  { href: "/portfolio", label: "Portfolio" },
  { href: "/invest", label: "Invest" },
  { href: "/sip", label: "SIP / SWP" },
  { href: "/calculators", label: "Calculators" },
  { href: "/coach", label: "AI Coach" },
];

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [loggedIn, setLoggedIn] = useState(false);

  useEffect(() => {
    setLoggedIn(Boolean(localStorage.getItem("wf_token")));
  }, [pathname]);

  const handleLogout = () => {
    localStorage.removeItem("wf_token");
    setLoggedIn(false);
    router.push("/login");
  };

  return (
    <header className="border-b border-slate-800 bg-slate-950/90 backdrop-blur sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-center gap-2 font-bold text-lg text-emerald-400">
            <TrendingUp className="w-5 h-5" />
            <span>WealthFlow AI</span>
          </Link>
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/40">
            <ShieldAlert className="w-3.5 h-3.5" />
            Paper Trading — Virtual Funds
          </span>
        </div>

        <nav className="flex flex-wrap items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition ${
                  active
                    ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
          {loggedIn ? (
            <button
              onClick={handleLogout}
              className="ml-2 px-3 py-1.5 rounded-md text-sm font-medium bg-slate-800 text-slate-200 hover:bg-slate-700"
            >
              Logout
            </button>
          ) : (
            <Link
              href="/login"
              className="ml-2 px-3 py-1.5 rounded-md text-sm font-medium bg-emerald-600 text-white hover:bg-emerald-500"
            >
              Login
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}
