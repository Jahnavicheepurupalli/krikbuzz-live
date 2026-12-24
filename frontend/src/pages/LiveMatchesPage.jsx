import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Radio, Calendar, CheckCircle2, AlertCircle, RefreshCw, MapPin, Globe } from "lucide-react";
import { api } from "../api/client";

const FORMAT_FILTERS = [
  { key: "all", label: "All Formats" },
  { key: "test", label: "Test" },
  { key: "odi", label: "ODI" },
  { key: "t20", label: "T20" },
  { key: "t10", label: "T10" },
];

const CATEGORY_FILTERS = [
  { key: "all", label: "All" },
  { key: "international", label: "International" },
  { key: "domestic", label: "Domestic / Leagues" },
];

function formatScoreLine(score = []) {
  if (!Array.isArray(score) || score.length === 0) return null;
  return score.map((s, i) => (
    <div key={i} className="flex items-center justify-between text-sm">
      <span className="truncate text-slate-300">{s.inning || "Innings"}</span>
      <span className="ml-2 font-bold text-white">
        {s.r}/{s.w} <span className="text-xs font-normal text-slate-400">({s.o} ov)</span>
      </span>
    </div>
  ));
}

export default function LiveMatchesPage({ filter = "live" }) {
  const [statusTab, setStatusTab] = useState(filter);
  const [formatFilter, setFormatFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [providerState, setProviderState] = useState({
    status: "loading",
    matches: [],
    formats: {},
    message: "",
  });

  useEffect(() => {
    setStatusTab(filter);
  }, [filter]);

  const load = () => {
    setProviderState((prev) => ({ ...prev, status: "loading", message: "" }));
    const endpoint =
      statusTab === "all"
        ? "/api/matches/all"
        : statusTab === "upcoming"
        ? "/api/matches/upcoming"
        : statusTab === "completed"
        ? "/api/matches/completed"
        : "/api/matches/live";
    api
      .get(endpoint, { params: { format: formatFilter, category: categoryFilter } })
      .then((res) => setProviderState(res.data))
      .catch(() =>
        setProviderState({
          status: "unavailable",
          matches: [],
          formats: {},
          message: "Unable to contact backend live-match service.",
        })
      );
  };

  useEffect(() => {
    load();
  }, [statusTab, formatFilter, categoryFilter]);

  const titleMap = {
    all: { title: "All Cricket Matches", icon: Globe, empty: "No matches available right now." },
    live: { title: "Live Matches", icon: Radio, empty: "No live matches available right now." },
    upcoming: { title: "Upcoming Matches", icon: Calendar, empty: "No upcoming matches available right now." },
    completed: { title: "Completed Matches", icon: CheckCircle2, empty: "No completed matches available right now." },
  };
  const cfg = titleMap[statusTab] || titleMap.all;
  const Icon = cfg.icon;

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-pitch-500/20 text-pitch-400">
            <Icon className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">{cfg.title}</h1>
            <p className="text-xs text-slate-400">
              International, ICC, IPL, domestic leagues & all supported formats.
            </p>
          </div>
        </div>
        <button
          onClick={load}
          className="inline-flex items-center gap-1.5 rounded-lg border border-navy-700 bg-navy-900 px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-navy-800"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {/* Status + Category + Format Filters */}
      <div className="space-y-3 rounded-2xl border border-navy-800 bg-navy-900/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1.5">
            {[
              { key: "all", label: "All Matches" },
              { key: "live", label: "Live" },
              { key: "upcoming", label: "Upcoming" },
              { key: "completed", label: "Completed" },
            ].map((t) => (
              <button
                key={t.key}
                onClick={() => setStatusTab(t.key)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  statusTab === t.key
                    ? "bg-pitch-500 text-navy-950"
                    : "bg-navy-950 text-slate-300 hover:bg-navy-800"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap gap-1.5">
            {CATEGORY_FILTERS.map((c) => (
              <button
                key={c.key}
                onClick={() => setCategoryFilter(c.key)}
                className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                  categoryFilter === c.key
                    ? "border-pitch-500/60 bg-pitch-500/15 text-pitch-300"
                    : "border-navy-700 bg-navy-950 text-slate-400 hover:text-white"
                }`}
              >
                {c.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex flex-wrap gap-1.5 border-t border-navy-800 pt-2.5">
          {FORMAT_FILTERS.map((f) => {
            const count = providerState.formats?.[f.key];
            return (
              <button
                key={f.key}
                onClick={() => setFormatFilter(f.key)}
                className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                  formatFilter === f.key
                    ? "border-sky-500/60 bg-sky-500/20 text-sky-300"
                    : "border-navy-700 bg-navy-950 text-slate-400 hover:text-white"
                }`}
              >
                {f.label}
                {typeof count === "number" ? ` (${count})` : ""}
              </button>
            );
          })}
        </div>
      </div>

      {providerState.status === "loading" && (
        <div className="grid gap-4 sm:grid-cols-2">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-36 animate-pulse rounded-2xl border border-navy-800 bg-navy-900" />
          ))}
        </div>
      )}

      {(providerState.status === "unconfigured" || providerState.status === "unavailable") && (
        <div className="rounded-2xl border border-amber-500/40 bg-amber-500/10 p-6">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-300" />
            <div className="flex-1">
              <h2 className="font-semibold text-amber-200">Unable to load cricket matches</h2>
              <p className="mt-1 text-sm text-amber-100/80">{providerState.message}</p>
              <button
                onClick={load}
                className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/30"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Retry
              </button>
            </div>
          </div>
        </div>
      )}

      {providerState.status !== "loading" &&
        providerState.status !== "unconfigured" &&
        providerState.status !== "unavailable" &&
        (providerState.matches || []).length === 0 && (
          <div className="rounded-2xl border border-navy-700 bg-navy-900 p-10 text-center">
            <Icon className="mx-auto h-8 w-8 text-slate-600" />
            <p className="mt-3 text-base font-medium text-slate-200">{cfg.empty}</p>
            <p className="mt-1 text-xs text-slate-500">
              Try switching to <strong>All Formats</strong> or check the{" "}
              <Link to="/schedule" className="text-pitch-400 hover:underline">
                Fixtures & Schedule
              </Link>{" "}
              page.
            </p>
          </div>
        )}

      {(providerState.matches || []).length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2">
          {providerState.matches.map((m) => {
            const matchBadge = m.match_ended ? "COMPLETED" : m.match_started ? "LIVE" : "UPCOMING";
            return (
              <Link
                key={m.id}
                to={`/match/${m.id}`}
                className="flex flex-col justify-between rounded-2xl border border-navy-700 bg-navy-900 p-5 shadow-lg transition hover:border-pitch-500/50"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                          matchBadge === "LIVE"
                            ? "bg-pitch-500/20 text-pitch-400"
                            : matchBadge === "UPCOMING"
                            ? "bg-sky-500/20 text-sky-300"
                            : "bg-slate-700/60 text-slate-200"
                        }`}
                      >
                        {matchBadge}
                      </span>
                      <span className="rounded border border-navy-700 bg-navy-950 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-300">
                        {m.category === "international" ? "INTL" : "LEAGUE"}
                      </span>
                    </div>
                    <span className="text-xs font-semibold uppercase text-sky-400">
                      {(m.format || m.match_type || "OTHER").toUpperCase()}
                    </span>
                  </div>

                  {Array.isArray(m.team_info) && m.team_info.length >= 2 ? (
                    <div className="mt-3 flex flex-wrap items-center gap-3">
                      {m.team_info.slice(0, 2).map((t, idx) => (
                        <div key={idx} className="flex items-center gap-1.5">
                          {t.img && (
                            <img
                              src={t.img}
                              alt={t.shortname || t.name}
                              className="h-6 w-6 rounded-full object-cover"
                            />
                          )}
                          <span className="text-sm font-semibold text-white">
                            {t.shortname || t.name}
                          </span>
                          {idx === 0 && <span className="ml-1 text-xs text-slate-500">vs</span>}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <h3 className="mt-3 text-base font-bold text-white">{m.name}</h3>
                  )}

                  {m.score && m.score.length > 0 && (
                    <div className="mt-3 space-y-1 rounded-xl border border-navy-800 bg-navy-950/70 p-3">
                      {formatScoreLine(m.score)}
                    </div>
                  )}

                  <p className="mt-3 text-sm text-slate-300">{m.status}</p>
                </div>

                {m.venue && (
                  <p className="mt-3 inline-flex items-center gap-1 text-xs text-slate-500">
                    <MapPin className="h-3.5 w-3.5 shrink-0" /> {m.venue}
                  </p>
                )}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
