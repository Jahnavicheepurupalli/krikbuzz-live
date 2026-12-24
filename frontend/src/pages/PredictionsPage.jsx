import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { Link } from "react-router-dom";

const BUCKETS = ["0-5", "6-10", "11+"];

export default function PredictionsPage() {
  const { user } = useAuth();
  const [match, setMatch] = useState(null);
  const [predictions, setPredictions] = useState([]);
  const [selected, setSelected] = useState("6-10");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = () => {
    api.get("/api/matches/demo").then((res) => setMatch(res.data.match)).catch(() => {});
    if (user) {
      api
        .get("/api/matches/demo/predictions/history")
        .then((res) => setPredictions(res.data.predictions || []))
        .catch(() => {});
    }
  };

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 4000);
    return () => clearInterval(timer);
  }, [user]);

  const nextOver = match ? Math.floor((match.legal_balls || 0) / 6) + 1 : 1;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setSubmitting(true);
    try {
      await api.post("/api/matches/demo/predictions", {
        innings: match?.current_innings || 1,
        over: nextOver,
        bucket: selected,
      });
      setMessage(`Prediction locked for Over ${nextOver}: ${selected} runs!`);
      loadData();
    } catch (err) {
      setError(err.response?.data?.error || "Could not submit prediction.");
      if (err.response?.data?.prediction) {
        loadData();
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-6">
      <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
        <h1 className="text-2xl font-bold text-white">Predict Next Over</h1>
        <p className="mt-1 text-sm text-slate-400">
          Exact bucket: <span className="font-semibold text-pitch-400">10 pts</span> • Adjacent
          bucket: <span className="font-semibold text-amber-300">3 pts</span>
        </p>

        {!user ? (
          <div className="mt-5 rounded-xl border border-navy-700 bg-navy-950 p-4 text-sm text-slate-300">
            Please{" "}
            <Link to="/login" className="font-semibold text-pitch-400 hover:underline">
              login
            </Link>{" "}
            to submit predictions and earn leaderboard points.
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <p className="text-sm text-slate-300">
              Target: <span className="font-semibold text-white">Innings {match?.current_innings || 1}</span>,{" "}
              <span className="font-semibold text-pitch-400">Over {nextOver}</span>
            </p>
            <div className="grid grid-cols-3 gap-3">
              {BUCKETS.map((b) => (
                <button
                  key={b}
                  type="button"
                  onClick={() => setSelected(b)}
                  className={`rounded-xl border py-3 text-lg font-bold transition ${
                    selected === b
                      ? "border-pitch-500 bg-pitch-500/20 text-pitch-400"
                      : "border-navy-700 bg-navy-950 text-slate-300 hover:border-navy-600"
                  }`}
                >
                  {b}
                </button>
              ))}
            </div>
            {message && (
              <div className="rounded-lg border border-pitch-500/40 bg-pitch-500/15 px-3 py-2 text-sm text-pitch-300">
                {message}
              </div>
            )}
            {error && (
              <div className="rounded-lg border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-sm text-rose-300">
                {error}
              </div>
            )}
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-pitch-500 px-6 py-2.5 font-semibold text-navy-950 hover:bg-pitch-400 disabled:opacity-60"
            >
              {submitting ? "Submitting..." : `Submit Prediction (${selected})`}
            </button>
          </form>
        )}
      </div>

      {user && (
        <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
          <h2 className="text-lg font-bold text-white">Your Prediction History</h2>
          {predictions.length === 0 ? (
            <p className="mt-3 text-sm text-slate-400">You haven't made any predictions yet.</p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-navy-700 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="py-2">Innings</th>
                    <th className="py-2">Over</th>
                    <th className="py-2">Pick</th>
                    <th className="py-2">Actual</th>
                    <th className="py-2">Status</th>
                    <th className="py-2 text-right">Points</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-800">
                  {predictions.map((p) => (
                    <tr key={p.id}>
                      <td className="py-2.5 text-slate-300">{p.innings}</td>
                      <td className="py-2.5 text-slate-300">{p.over}</td>
                      <td className="py-2.5 font-semibold text-white">{p.bucket}</td>
                      <td className="py-2.5 text-slate-300">
                        {p.actual_runs !== null ? p.actual_runs : "—"}
                      </td>
                      <td className="py-2.5 capitalize text-slate-400">{p.status}</td>
                      <td className="py-2.5 text-right font-bold text-pitch-400">
                        {p.points !== null ? p.points : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
