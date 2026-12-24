import { useState } from "react";
import { Sparkles, Send, Trash2 } from "lucide-react";
import { api } from "../api/client";

const SUGGESTED = [
  "Who is the top scorer?",
  "What is the current score?",
  "How many wickets have fallen?",
  "What is the current run rate?",
  "What happened in the latest delivery?",
];

export default function AskAIPage() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const ask = async (q) => {
    const trimmed = q.trim();
    if (!trimmed) return;
    setError("");
    setLoading(true);
    setHistory((prev) => [...prev, { role: "user", text: trimmed }]);
    setQuestion("");
    try {
      const res = await api.post("/api/matches/demo/ask", { question: trimmed });
      setHistory((prev) => [...prev, { role: "ai", text: res.data.answer }]);
    } catch (err) {
      setError(err.response?.data?.error || "AI assistant is temporarily unavailable.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-6">
      <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="h-6 w-6 text-pitch-400" />
            <div>
              <h1 className="text-2xl font-bold text-white">Ask the Match AI</h1>
              <p className="text-xs text-slate-400">
                Grounded exclusively on live stored match data in SQLite.
              </p>
            </div>
          </div>
          {history.length > 0 && (
            <button
              onClick={() => setHistory([])}
              className="inline-flex items-center gap-1 rounded-lg border border-navy-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-navy-800"
            >
              <Trash2 className="h-3.5 w-3.5" /> Clear
            </button>
          )}
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {SUGGESTED.map((s) => (
            <button
              key={s}
              onClick={() => ask(s)}
              disabled={loading}
              className="rounded-full border border-navy-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-300 hover:border-pitch-500/60 hover:text-pitch-400"
            >
              {s}
            </button>
          ))}
        </div>

        <div className="mt-5 min-h-[260px] space-y-3 rounded-xl border border-navy-800 bg-navy-950/70 p-4">
          {history.length === 0 ? (
            <p className="py-12 text-center text-sm text-slate-500">
              Ask a question about the live match or pick one of the suggestions above.
            </p>
          ) : (
            history.map((item, idx) => (
              <div
                key={idx}
                className={`rounded-xl px-4 py-2.5 text-sm ${
                  item.role === "user"
                    ? "ml-auto max-w-[80%] bg-pitch-500/20 text-pitch-100"
                    : "mr-auto max-w-[85%] border border-navy-700 bg-navy-900 text-slate-200"
                }`}
              >
                <span className="mb-0.5 block text-[11px] font-semibold uppercase text-slate-400">
                  {item.role === "user" ? "You" : "Krikbuzz AI"}
                </span>
                {item.text}
              </div>
            ))
          )}
          {loading && <p className="text-xs text-pitch-400">Thinking using verified match stats...</p>}
        </div>

        {error && (
          <div className="mt-3 rounded-lg border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-xs text-rose-300">
            {error}
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(question);
          }}
          className="mt-4 flex gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g., What is the current score?"
            className="flex-1 rounded-xl border border-navy-700 bg-navy-950 px-3.5 py-2.5 text-sm text-white outline-none focus:border-pitch-500"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-pitch-500 px-4 py-2.5 text-sm font-semibold text-navy-950 hover:bg-pitch-400 disabled:opacity-50"
          >
            <Send className="h-4 w-4" /> Ask
          </button>
        </form>
      </div>
    </div>
  );
}
