import { useCallback, useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { MapPin, ArrowLeft } from "lucide-react";
import { api } from "../api/client";
import { useMatchSocket } from "../hooks/useMatchSocket";
import StatusBadge from "../components/StatusBadge";

function ballPillClass(b) {
  if (b.wicket) return "bg-rose-500/25 text-rose-300 border-rose-500/50";
  if (b.runs === 6) return "bg-emerald-500/25 text-emerald-300 border-emerald-500/50";
  if (b.runs === 4) return "bg-sky-500/25 text-sky-300 border-sky-500/50";
  if (b.extra_type) return "bg-amber-500/20 text-amber-300 border-amber-500/40";
  return "bg-navy-800 text-slate-200 border-navy-700";
}

function ballLabel(b) {
  if (b.wicket) return "W";
  if (b.extra_type === "wide") return `${b.extras}wd`;
  if (b.extra_type === "no-ball") return `${b.runs + b.extras}nb`;
  if (b.extra_type === "bye") return `${b.extras}b`;
  if (b.extra_type === "leg-bye") return `${b.extras}lb`;
  return String(b.runs);
}

function ProviderMatchView({ match }) {
  const statusLabel = match.match_ended
    ? "COMPLETED"
    : match.match_started
    ? "LIVE"
    : "UPCOMING";

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <Link to="/live" className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-white">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to Matches
      </Link>
      <section className="rounded-2xl border border-navy-700 bg-gradient-to-br from-navy-900 to-navy-800 p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="rounded-full bg-pitch-500/20 px-3 py-0.5 text-xs font-bold text-pitch-400">
            {statusLabel}
          </span>
          <span className="text-xs uppercase text-slate-400">{match.match_type || "CRICKET"}</span>
        </div>

        <h1 className="mt-3 text-2xl font-bold text-white md:text-3xl">{match.name}</h1>

        {Array.isArray(match.team_info) && match.team_info.length >= 2 && (
          <div className="mt-4 flex flex-wrap items-center gap-4">
            {match.team_info.slice(0, 2).map((t, idx) => (
              <div key={idx} className="flex items-center gap-2 rounded-xl border border-navy-700 bg-navy-950/70 px-3 py-2">
                {t.img && <img src={t.img} alt={t.name} className="h-7 w-7 rounded-full object-cover" />}
                <span className="font-semibold text-white">{t.name}</span>
              </div>
            ))}
          </div>
        )}

        {Array.isArray(match.score) && match.score.length > 0 ? (
          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            {match.score.map((s, idx) => (
              <div key={idx} className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
                <p className="text-xs uppercase text-slate-400">{s.inning}</p>
                <p className="mt-1 text-3xl font-extrabold text-white">
                  {s.r}/{s.w} <span className="text-base font-medium text-pitch-400">({s.o} ov)</span>
                </p>
              </div>
            ))}
          </div>
        ) : (
          <p className="mt-4 text-sm text-slate-400">Score updates are not available yet for this match.</p>
        )}

        <p className="mt-4 text-sm text-slate-200">{match.status}</p>
        {match.venue && (
          <p className="mt-2 inline-flex items-center gap-1 text-xs text-slate-400">
            <MapPin className="h-3.5 w-3.5" /> {match.venue}
          </p>
        )}
      </section>
    </div>
  );
}

export default function LiveMatchPage() {
  const { matchId = "" } = useParams();
  const [match, setMatch] = useState(null);
  const [source, setSource] = useState("database");
  const [balls, setBalls] = useState([]);
  const [initialSince, setInitialSince] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    setMatch(null);
    setBalls([]);
    setInitialSince(0);
    api
      .get(`/api/matches/${matchId}`)
      .then(async (mRes) => {
        if (!active) return;
        setMatch(mRes.data.match);
        const src = mRes.data.source || "database";
        setSource(src);
        if (src === "database") {
          const bRes = await api.get(`/api/matches/${matchId}/balls?since=0`);
          if (!active) return;
          const list = bRes.data.balls || [];
          setBalls([...list].reverse().slice(0, 60));
          if (list.length > 0) setInitialSince(list[list.length - 1].seq);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(err.response?.data?.error || "Unable to load match details.");
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [matchId]);

  const handleBall = useCallback((ball) => {
    setBalls((prev) => {
      if (prev.some((b) => b.seq === ball.seq)) return prev;
      return [ball, ...prev].slice(0, 60);
    });
    if (ball.score) {
      setMatch((prev) => (prev ? { ...prev, ...ball.score } : prev));
    }
  }, []);

  const handleCommentary = useCallback((payload) => {
    setBalls((prev) =>
      prev.map((b) =>
        b.seq === payload.seq ? { ...b, commentary: payload.commentary, ai_commentary: payload.commentary } : b
      )
    );
  }, []);

  const { status } = useMatchSocket(source === "database" ? matchId : "", initialSince, {
    onBall: handleBall,
    onCommentary: handleCommentary,
  });

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-12 text-center text-slate-400">
        Loading match details...
      </div>
    );
  }

  if (error || !match) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-6 text-rose-300">
          {error || "Match not found."}
        </div>
      </div>
    );
  }

  if (source === "provider") {
    return <ProviderMatchView match={match} />;
  }

  const recentBalls = balls.slice(0, 12);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      <section className="rounded-2xl border border-navy-700 bg-gradient-to-br from-navy-900 to-navy-800 p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Innings {match.current_innings}
            </p>
            <h1 className="mt-1 text-xl font-bold text-white md:text-2xl">{match.name}</h1>
          </div>
          <StatusBadge status={status} />
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
            <p className="text-xs uppercase text-slate-400">{match.batting_team} (Batting)</p>
            <p className="mt-1 text-4xl font-extrabold text-white">
              {match.total_runs}/{match.wickets}
            </p>
            <p className="mt-1 text-sm text-slate-400">vs {match.bowling_team}</p>
          </div>
          <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
            <p className="text-xs uppercase text-slate-400">Overs</p>
            <p className="mt-1 text-4xl font-extrabold text-pitch-400">{match.current_over}</p>
            <p className="mt-1 text-sm text-slate-400">{match.legal_balls} legal deliveries</p>
          </div>
          <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
            <p className="text-xs uppercase text-slate-400">Current Run Rate</p>
            <p className="mt-1 text-4xl font-extrabold text-white">
              {Number(match.current_run_rate || 0).toFixed(2)}
            </p>
            <p className="mt-1 text-sm text-slate-400">Runs per over</p>
          </div>
        </div>

        <div className="mt-5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Recent Deliveries
          </p>
          <div className="flex flex-wrap gap-2">
            {recentBalls.length === 0 ? (
              <span className="text-sm text-slate-500">Waiting for the first delivery...</span>
            ) : (
              recentBalls.map((b) => (
                <span
                  key={b.seq}
                  className={`inline-flex h-9 min-w-[2.25rem] items-center justify-center rounded-full border px-2 text-xs font-bold ${ballPillClass(
                    b
                  )}`}
                >
                  {ballLabel(b)}
                </span>
              ))
            )}
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
        <h2 className="text-lg font-bold text-white">Ball-by-Ball Commentary</h2>
        <div className="mt-4 space-y-3">
          {balls.length === 0 ? (
            <p className="text-sm text-slate-400">No deliveries recorded yet.</p>
          ) : (
            balls.map((b) => (
              <article
                key={b.seq}
                className="flex items-start gap-3 rounded-xl border border-navy-700/80 bg-navy-950/60 p-3.5"
              >
                <span
                  className={`mt-0.5 inline-flex h-9 min-w-[2.5rem] shrink-0 items-center justify-center rounded-lg border text-xs font-bold ${ballPillClass(
                    b
                  )}`}
                >
                  {ballLabel(b)}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-x-2 text-xs text-slate-400">
                    <span className="font-semibold text-pitch-400">
                      {b.over}.{b.ball}
                    </span>
                    <span>
                      {b.bowler} to {b.batsman}
                    </span>
                  </div>
                  <p className="mt-1 text-sm text-slate-200">
                    {b.commentary || b.ai_commentary || "Generating commentary..."}
                  </p>
                </div>
              </article>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
