import { useEffect, useState } from "react";
import { Trophy } from "lucide-react";
import { api } from "../api/client";

export default function LeaderboardPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = () => {
      api
        .get("/api/matches/demo/leaderboard")
        .then((res) => setRows(res.data.leaderboard || []))
        .catch(() => setError("Unable to load leaderboard."))
        .finally(() => setLoading(false));
    };
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="mx-auto max-w-4xl px-4 py-6">
      <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
        <div className="flex items-center gap-2">
          <Trophy className="h-6 w-6 text-pitch-400" />
          <h1 className="text-2xl font-bold text-white">Leaderboard</h1>
        </div>
        <p className="mt-1 text-sm text-slate-400">Live rankings for match predictions.</p>

        {loading ? (
          <p className="mt-6 text-sm text-slate-400">Loading rankings...</p>
        ) : error ? (
          <p className="mt-6 text-sm text-rose-300">{error}</p>
        ) : rows.length === 0 ? (
          <p className="mt-6 text-sm text-slate-400">
            No scored predictions yet. Be the first to predict the next over!
          </p>
        ) : (
          <div className="mt-5 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-navy-700 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-2.5">Rank</th>
                  <th className="py-2.5">Fan</th>
                  <th className="py-2.5 text-center">Correct</th>
                  <th className="py-2.5 text-center">Total</th>
                  <th className="py-2.5 text-right">Points</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800">
                {rows.map((r) => (
                  <tr key={r.user_id} className="hover:bg-navy-800/40">
                    <td className="py-3 font-bold text-pitch-400">#{r.rank}</td>
                    <td className="py-3 font-medium text-white">{r.username}</td>
                    <td className="py-3 text-center text-slate-300">{r.correct_predictions}</td>
                    <td className="py-3 text-center text-slate-400">{r.total_predictions}</td>
                    <td className="py-3 text-right font-extrabold text-white">{r.total_points}</td>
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
