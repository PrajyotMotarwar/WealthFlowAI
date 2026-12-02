"use client";

import { useState } from "react";
import useSWR from "swr";
import { api, fetcher } from "@/services/api";

export default function SettingsPage() {
  const { data: user, mutate } = useSWR("/api/auth/me", fetcher);
  const { data: quiz } = useSWR("/api/auth/risk-quiz", fetcher);
  const { data: health } = useSWR("/health", fetcher);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<any>(null);

  const submitQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post("/api/auth/risk-quiz", answers);
    setQuizResult(res.data);
    mutate();
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-2xl font-bold text-white">Settings & Risk Profile</h1>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-2 text-sm">
        <h2 className="font-semibold text-white">Account & System Status</h2>
        {user ? (
          <>
            <div>Name: <strong>{user.full_name}</strong> ({user.email})</div>
            <div>Risk Profile: <strong className="capitalize text-emerald-400">{user.risk_profile}</strong> (Score: {user.risk_score}/100)</div>
          </>
        ) : (
          <div className="text-slate-400">Sign in to view account profile.</div>
        )}
        {health && (
          <div className="text-xs text-slate-400 pt-2">
            Backend: {health.status} · LLM Provider: {health.llm_provider} · Redis Connected: {String(health.redis_connected)} · Paper Trading Only: {String(health.paper_trading_only)}
          </div>
        )}
      </div>

      {quiz?.questions && (
        <form onSubmit={submitQuiz} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <h2 className="font-semibold text-white">Risk Tolerance Assessment</h2>
          {quiz.questions.map((q: any) => (
            <div key={q.id} className="space-y-1.5">
              <div className="text-sm font-medium text-slate-200">{q.question}</div>
              <div className="space-y-1">
                {q.options.map((opt: any, i: number) => (
                  <label key={i} className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                    <input
                      type="radio"
                      name={q.id}
                      onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: opt.score }))}
                      required
                    />
                    <span>{opt.label}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
          <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium">
            Update Risk Profile
          </button>
          {quizResult && (
            <div className="p-3 rounded-lg bg-emerald-500/15 text-emerald-300 text-xs">
              Updated: {quizResult.risk_profile} ({quizResult.risk_score}/100) · Suggested Equity Range: {quizResult.suggested_equity_allocation}
            </div>
          )}
        </form>
      )}
    </div>
  );
}
