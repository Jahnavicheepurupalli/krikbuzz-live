import { useEffect, useState } from "react";
import { ClipboardList } from "lucide-react";
import { api } from "../api/client";

export default function ScorecardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = () => {
      api
        .get("/api/matches/demo/scorecard")
        .then((res) => setData(res.data))
        .catch((err) => setError(err.response?.data?.error || "Unable to load scorecard."))
        .finally(() => setLoading(false));
    };
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 text-center text-slate-400">
        Loading scorecard...
      </div>
    );
  }
  if (error || !data) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10">
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-5 text-rose-300">
          {error || "No scorecard available."}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ClipboardList className="h-6 w-6 text-pitch-400" />
            <h1 className="text-2xl font-bold text-white">Scorecard</h1>
          </div>
          <span className="rounded-full border border-navy-700 bg-navy-950 px-3 py-1 text-xs text-slate-300">
            Innings {data.innings} • Extras: <strong className="text-white">{data.extras}</strong>
          </span>
        </div>

        <h2 className="mt-6 text-sm font-semibold uppercase tracking-wider text-pitch-400">
          Batting ({data.match?.batting_team})
        </h2>
        <div className="mt-2 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-navy-700 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-2">Batter</th>
                <th className="py-2 text-right">R</th>
                <th className="py-2 text-right">B</th>
                <th className="py-2 text-right">4s</th>
                <th className="py-2 text-right">6s</th>
                <th className="py-2 text-right">SR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {data.batting.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-4 text-center text-slate-500">
                    No batting figures recorded yet.
                  </td>
                </tr>
              ) : (
                data.batting.map((b) => (
                  <tr key={b.name}>
                    <td className="py-2.5 font-medium text-white">
                      {b.name} {!b.out && <span className="text-xs text-pitch-400">*</span>}
                    </td>
                    <td className="py-2.5 text-right font-bold text-white">{b.runs}</td>
                    <td className="py-2.5 text-right text-slate-300">{b.balls}</td>
                    <td className="py-2.5 text-right text-slate-300">{b.fours}</td>
                    <td className="py-2.5 text-right text-slate-300">{b.sixes}</td>
                    <td className="py-2.5 text-right text-slate-400">{b.strike_rate}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <h2 className="mt-8 text-sm font-semibold uppercase tracking-wider text-pitch-400">
          Bowling ({data.match?.bowling_team})
        </h2>
        <div className="mt-2 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-navy-700 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-2">Bowler</th>
                <th className="py-2 text-right">O</th>
                <th className="py-2 text-right">R</th>
                <th className="py-2 text-right">W</th>
                <th className="py-2 text-right">Econ</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {data.bowling.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-4 text-center text-slate-500">
                    No bowling figures recorded yet.
                  </td>
                </tr>
              ) : (
                data.bowling.map((bw) => (
                  <tr key={bw.name}>
                    <td className="py-2.5 font-medium text-white">{bw.name}</td>
                    <td className="py-2.5 text-right text-slate-300">{bw.overs}</td>
                    <td className="py-2.5 text-right text-slate-300">{bw.runs}</td>
                    <td className="py-2.5 text-right font-bold text-pitch-400">{bw.wickets}</td>
                    <td className="py-2.5 text-right text-slate-400">{bw.economy}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
