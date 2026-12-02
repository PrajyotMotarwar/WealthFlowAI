"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/services/api";

export default function LoginPage() {
  const router = useRouter();
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState("demo@wealthflow.local");
  const [password, setPassword] = useState("demo1234");
  const [fullName, setFullName] = useState("Aarav Mehta");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isRegister) {
        await api.post("/api/auth/register", { email, password, full_name: fullName });
      }
      const res = await api.post("/api/auth/login", { email, password });
      localStorage.setItem("wf_token", res.data.access_token);
      router.push("/");
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d: any) => d?.msg || JSON.stringify(d)).join(", ")
        : typeof detail === "string"
        ? detail
        : "Authentication failed";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto mt-12 bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-5">
      <div>
        <h1 className="text-xl font-bold text-white">{isRegister ? "Create Paper Account" : "Sign In to WealthFlow AI"}</h1>
        <p className="text-xs text-amber-300 mt-1">Paper Trading — Virtual Funds Only</p>
      </div>

      {error && <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/40 text-red-300 text-sm">{error}</div>}

      <form onSubmit={handleSubmit} className="space-y-4">
        {isRegister && (
          <div>
            <label className="block text-xs text-slate-400 mb-1">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white text-sm"
              required
            />
          </div>
        )}
        <div>
          <label className="block text-xs text-slate-400 mb-1">Email</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white text-sm"
            required
          />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white text-sm"
            required
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-sm"
        >
          {loading ? "Please wait..." : isRegister ? "Register & Start Paper Portfolio" : "Sign In"}
        </button>
      </form>

      <button
        onClick={() => setIsRegister(!isRegister)}
        className="w-full text-center text-xs text-slate-400 hover:text-emerald-400"
      >
        {isRegister ? "Already have an account? Sign in" : "Need a new paper account? Register"}
      </button>
    </div>
  );
}
