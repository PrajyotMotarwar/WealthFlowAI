"use client";

import { useState } from "react";
import { api } from "@/services/api";

interface Message {
  role: "user" | "assistant";
  content: string;
  interrupt?: any;
  thread_id?: string;
}

export default function CoachPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content:
        "Hello! I am your WealthFlow AI Financial Coach. Ask about diversification, asset allocation, or propose a paper trade. This is educational information, not investment advice.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const text = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);
    try {
      const res = await api.post("/api/orchestrator/chat", { message: text });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.data.response,
          interrupt: res.data.interrupt,
          thread_id: res.data.thread_id,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: err?.response?.data?.detail || "Please sign in first." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleInterruptDecision = async (threadId: string, approved: boolean) => {
    const res = await api.post("/api/orchestrator/resume", {
      thread_id: threadId,
      approved,
    });
    setMessages((prev) => [...prev, { role: "assistant", content: res.data.response }]);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Financial Coach & Orchestrator</h1>
        <p className="text-xs text-amber-300">Paper Trading — Virtual Funds | Educational information only</p>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 h-[460px] overflow-y-auto space-y-3">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-xl px-4 py-3 text-sm whitespace-pre-wrap ${
                m.role === "user" ? "bg-emerald-600 text-white" : "bg-slate-950 border border-slate-800 text-slate-200"
              }`}
            >
              <div>{m.content}</div>
              {m.interrupt && m.thread_id && (
                <div className="mt-3 p-3 rounded-lg bg-amber-500/10 border border-amber-500/40 space-y-2">
                  <div className="text-xs font-semibold text-amber-300">Approval Gate: {m.interrupt.message}</div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleInterruptDecision(m.thread_id!, true)}
                      className="px-3 py-1 rounded bg-emerald-600 text-white text-xs font-medium"
                    >
                      Approve Paper Trade
                    </button>
                    <button
                      onClick={() => handleInterruptDecision(m.thread_id!, false)}
                      className="px-3 py-1 rounded bg-red-600/30 text-red-300 text-xs font-medium"
                    >
                      Reject
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && <div className="text-xs text-slate-400">Thinking...</div>}
      </div>

      <form onSubmit={sendMessage} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about SIPs, portfolio risk, or say 'Buy 2 AAPL'..."
          className="flex-1 px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-sm text-white"
        />
        <button type="submit" disabled={loading} className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
          Send
        </button>
      </form>
    </div>
  );
}
