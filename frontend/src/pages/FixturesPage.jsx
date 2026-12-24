import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar, Clock, MapPin, RefreshCw, AlertCircle, Search } from "lucide-react";
import { api } from "../api/client";

function formatIST(dateTimeGmt) {
  if (!dateTimeGmt) {
    return { dateKey: "TBD", dayLabel: "DATE UNAVAILABLE", timeLabel: "Time unavailable" };
  }
  const hasZone = /Z$|[+-]\d{2}:\d{2}$/.test(dateTimeGmt);
  const d = new Date(hasZone ? dateTimeGmt : `${dateTimeGmt}Z`);
  if (Number.isNaN(d.getTime())) {
    return { dateKey: "TBD", dayLabel: "DATE UNAVAILABLE", timeLabel: "Time unavailable" };
  }
  const dateKey = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(d);
  const dayLabel = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    weekday: "long",
    day: "numeric",
    month: "long",
  })
    .format(d)
    .toUpperCase();
  const timeLabel = `${new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  }).format(d)} IST`;
  return { dateKey, dayLabel, timeLabel };
}

function getTodayISTOffset(days = 0) {
  const d = new Date(Date.now() + days * 86400000);
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(d);
}

export default function FixturesPage() {
  const [tab, setTab] = useState("today");
  const [formatFilter, setFormatFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [seriesList, setSeriesList] = useState([]);
  const [seriesStatus, setSeriesStatus] = useState("idle");
  const [selectedSeries, setSelectedSeries] = useState(null);
  const [seriesFixtures, setSeriesFixtures] = useState({ status: "idle", matches: [] });
  const [state, setState] = useState({
    status: "loading",
    live: [],
    upcoming: [],
    completed: [],
    matches: [],
    formats: {},
    message: "",
  });
  const [selectedDate, setSelectedDate] = useState("");
  const [search, setSearch] = useState("");

  const loadSeries = () => {
    setSeriesStatus("loading");
    setSelectedSeries(null);
    api
      .get("/api/matches/series")
      .then((res) => {
        setSeriesList(res.data.series || []);
        setSeriesStatus(res.data.status === "ok" ? "ok" : "unavailable");
      })
      .catch(() => setSeriesStatus("unavailable"));
  };

  const openSeries = (s) => {
    setSelectedSeries(s);
    setSeriesFixtures({ status: "loading", matches: [] });
    api
      .get(`/api/matches/series/${s.id}`)
      .then((res) =>
        setSeriesFixtures({
          status: res.data.status === "ok" ? "ok" : "unavailable",
          matches: res.data.matches || [],
        })
      )
      .catch(() => setSeriesFixtures({ status: "unavailable", matches: [] }));
  };

  const load = () => {
    setState((s) => ({ ...s, status: "loading", message: "" }));
    api
      .get("/api/matches/schedule", { params: { format: formatFilter, category: categoryFilter } })
      .then((res) => setState(res.data))
      .catch(() =>
        setState({
          status: "unavailable",
          live: [],
          upcoming: [],
          completed: [],
          matches: [],
          formats: {},
          message: "Unable to load schedule from backend.",
        })
      );
  };

  useEffect(() => {
    if (tab === "series") {
      if (seriesStatus === "idle") loadSeries();
    } else {
      load();
    }
  }, [tab, formatFilter, categoryFilter]);

  const todayKey = getTodayISTOffset(0);
  const tomorrowKey = getTodayISTOffset(1);
  const weekEndKey = getTodayISTOffset(7);

  const filteredMatches = useMemo(() => {
    const all = state.matches || [];
    const enriched = all.map((m) => {
      const ist = formatIST(m.date_time_gmt || m.date);
      const badge = m.match_ended ? "COMPLETED" : m.match_started ? "LIVE" : "UPCOMING";
      return { ...m, ist, badge };
    });

    return enriched.filter((m) => {
      if (selectedDate && m.ist.dateKey !== selectedDate) return false;
      if (search.trim()) {
        const q = search.trim().toLowerCase();
        const hay = `${m.name || ""} ${m.venue || ""} ${m.match_type || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      if (tab === "today") return m.ist.dateKey === todayKey;
      if (tab === "tomorrow") return m.ist.dateKey === tomorrowKey;
      if (tab === "week") return m.ist.dateKey >= todayKey && m.ist.dateKey <= weekEndKey;
      if (tab === "upcoming") return m.badge === "UPCOMING";
      if (tab === "completed") return m.badge === "COMPLETED";
      return true;
    });
  }, [state.matches, tab, selectedDate, search, todayKey, tomorrowKey, weekEndKey]);

  const grouped = useMemo(() => {
    const map = new Map();
    for (const m of filteredMatches) {
      if (!map.has(m.ist.dateKey)) {
        let label = m.ist.dayLabel;
        if (m.ist.dateKey === todayKey) label = `TODAY – ${label}`;
        else if (m.ist.dateKey === tomorrowKey) label = `TOMORROW – ${label}`;
        map.set(m.ist.dateKey, { label, items: [] });
      }
      map.get(m.ist.dateKey).items.push(m);
    }
    return Array.from(map.entries()).sort(([a], [b]) => a.localeCompare(b));
  }, [filteredMatches, todayKey, tomorrowKey]);

  const tabs = [
    { key: "today", label: "Today" },
    { key: "tomorrow", label: "Tomorrow" },
    { key: "week", label: "This Week" },
    { key: "upcoming", label: "Upcoming" },
    { key: "completed", label: "Completed" },
    { key: "series", label: "ICC & Series" },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-pitch-500/20 text-pitch-400">
            <Calendar className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Fixtures & Schedule</h1>
            <p className="text-xs text-slate-400">Real cricket schedules in IST (Asia/Kolkata).</p>
          </div>
        </div>
        <button
          onClick={load}
          className="inline-flex items-center gap-1.5 rounded-lg border border-navy-700 bg-navy-900 px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-navy-800"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      <div className="space-y-3 rounded-2xl border border-navy-800 bg-navy-900/70 p-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap gap-1.5">
            {tabs.map((t) => (
              <button
                key={t.key}
                onClick={() => setTab(t.key)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  tab === t.key
                    ? "bg-pitch-500 text-navy-950"
                    : "bg-navy-950 text-slate-300 hover:bg-navy-800"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
          <div className="ml-auto flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter team or venue..."
                className="rounded-lg border border-navy-700 bg-navy-950 py-1.5 pl-8 pr-3 text-xs text-white outline-none focus:border-pitch-500"
              />
            </div>
            <input
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              aria-label="Filter by date"
              className="rounded-lg border border-navy-700 bg-navy-950 px-2.5 py-1.5 text-xs text-white outline-none focus:border-pitch-500"
            />
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-navy-800 pt-2.5">
          <div className="flex flex-wrap gap-1.5">
            {["all", "test", "odi", "t20", "t10"].map((f) => (
              <button
                key={f}
                onClick={() => setFormatFilter(f)}
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase transition ${
                  formatFilter === f
                    ? "border-sky-500/60 bg-sky-500/20 text-sky-300"
                    : "border-navy-700 bg-navy-950 text-slate-400 hover:text-white"
                }`}
              >
                {f === "all" ? "All Formats" : f}
                {typeof state.formats?.[f] === "number" ? ` (${state.formats[f]})` : ""}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              { key: "all", label: "All" },
              { key: "international", label: "International" },
              { key: "domestic", label: "Domestic / Leagues" },
            ].map((c) => (
              <button
                key={c.key}
                onClick={() => setCategoryFilter(c.key)}
                className={`rounded-lg border px-2.5 py-0.5 text-[11px] font-medium transition ${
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
      </div>

      {state.status === "loading" && (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-24 animate-pulse rounded-2xl border border-navy-800 bg-navy-900" />
          ))}
        </div>
      )}

      {(state.status === "unconfigured" || state.status === "unavailable") && (
        <div className="flex items-start gap-3 rounded-2xl border border-amber-500/40 bg-amber-500/10 p-5 text-amber-100">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-300" />
          <div>
            <p className="font-semibold text-amber-200">Schedule Data Unavailable</p>
            <p className="mt-1 text-sm text-amber-100/80">{state.message}</p>
            <button
              onClick={load}
              className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/30"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Retry
            </button>
          </div>
        </div>
      )}

      {tab === "series" ? (
        selectedSeries ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <button
                  onClick={() => setSelectedSeries(null)}
                  className="text-xs font-semibold text-pitch-400 hover:underline"
                >
                  ← Back to All Series
                </button>
                <h2 className="mt-1 text-xl font-bold text-white">{selectedSeries.name}</h2>
              </div>
              <span className="rounded-full border border-navy-700 bg-navy-900 px-3 py-1 text-xs text-slate-300">
                {seriesFixtures.matches.length} fixtures
              </span>
            </div>
            {seriesFixtures.status === "loading" && (
              <div className="h-24 animate-pulse rounded-2xl border border-navy-800 bg-navy-900" />
            )}
            {seriesFixtures.status === "unavailable" && (
              <p className="text-sm text-amber-200">Fixtures unavailable for this series right now.</p>
            )}
            <div className="grid gap-3 md:grid-cols-2">
              {seriesFixtures.matches.map((m) => {
                const ist = formatIST(m.date_time_gmt || m.date);
                return (
                  <Link
                    key={m.id}
                    to={`/match/${m.id}`}
                    className="rounded-2xl border border-navy-700 bg-navy-900 p-4 transition hover:border-pitch-500/50"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="rounded bg-sky-500/20 px-2 py-0.5 font-bold uppercase text-sky-300">
                        {(m.format || m.match_type || "CRICKET").toUpperCase()}
                      </span>
                      <span className="inline-flex items-center gap-1 text-slate-400">
                        <Clock className="h-3.5 w-3.5" /> {ist.timeLabel}
                      </span>
                    </div>
                    <h3 className="mt-2 text-sm font-bold text-white">{m.name}</h3>
                    <p className="mt-1 text-xs text-pitch-400">{ist.dayLabel}</p>
                    {m.venue && (
                      <p className="mt-1.5 inline-flex items-center gap-1 text-xs text-slate-400">
                        <MapPin className="h-3.5 w-3.5 shrink-0" /> {m.venue}
                      </p>
                    )}
                  </Link>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {seriesStatus === "loading" && (
              <div className="col-span-2 h-24 animate-pulse rounded-2xl border border-navy-800 bg-navy-900" />
            )}
            {seriesStatus === "unavailable" && (
              <p className="col-span-2 text-sm text-amber-200">Series data temporarily unavailable.</p>
            )}
            {seriesStatus === "ok" &&
              seriesList.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => openSeries(s)}
                  className="rounded-2xl border border-navy-700 bg-navy-900 p-5 text-left shadow-lg transition hover:border-pitch-500/50"
                >
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                        s.is_icc
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-sky-500/20 text-sky-300"
                      }`}
                    >
                      {s.is_icc ? "ICC TOURNAMENT" : "SERIES"}
                    </span>
                    <span className="text-slate-400">
                      {s.start_date || "TBD"} {s.end_date ? `→ ${s.end_date}` : ""}
                    </span>
                  </div>
                  <h3 className="mt-2.5 text-base font-bold text-white">{s.name}</h3>
                  <div className="mt-1.5 flex items-center justify-between text-xs text-slate-400">
                    <span>
                      Matches: {s.matches} • Test: {s.test} • ODI: {s.odi} • T20: {s.t20}
                    </span>
                    <span className="font-semibold text-pitch-400">View Fixtures →</span>
                  </div>
                </button>
              ))}
          </div>
        )
      ) : (
        <>
          {state.status === "ok" && grouped.length === 0 && (
            <div className="rounded-2xl border border-navy-700 bg-navy-900 p-10 text-center text-sm text-slate-400">
              No fixtures scheduled for this filter.
            </div>
          )}

          {grouped.map(([dateKey, group]) => (
            <section key={dateKey} className="space-y-3">
              <h2 className="border-b border-navy-700 pb-1.5 text-xs font-bold tracking-wider text-pitch-400">
                {group.label}
              </h2>
              <div className="grid gap-3 md:grid-cols-2">
                {group.items.map((m) => (
                  <Link
                    key={m.id}
                    to={`/match/${m.id}`}
                    className="rounded-2xl border border-navy-700 bg-navy-900 p-5 shadow-lg transition hover:border-pitch-500/50"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                          m.badge === "LIVE"
                            ? "bg-pitch-500/20 text-pitch-400"
                            : m.badge === "UPCOMING"
                            ? "bg-sky-500/20 text-sky-300"
                            : "bg-slate-700/60 text-slate-200"
                        }`}
                      >
                        {m.badge}
                      </span>
                      <span className="inline-flex items-center gap-1 text-slate-400">
                        <Clock className="h-3.5 w-3.5" /> {m.ist.timeLabel}
                      </span>
                    </div>

                    {Array.isArray(m.team_info) && m.team_info.length >= 2 ? (
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        {m.team_info.slice(0, 2).map((t, idx) => (
                          <div key={idx} className="flex items-center gap-1.5">
                            {t.img && (
                              <img
                                src={t.img}
                                alt={t.shortname || t.name}
                                className="h-5 w-5 rounded-full object-cover"
                              />
                            )}
                            <span className="font-bold text-white">{t.name}</span>
                            {idx === 0 && <span className="mx-1 text-xs text-slate-500">vs</span>}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <h3 className="mt-2.5 text-base font-bold text-white">{m.name}</h3>
                    )}

                    <p className="mt-1.5 text-xs uppercase tracking-wide text-slate-500">
                      {m.match_type || "CRICKET"} • {m.status}
                    </p>
                    {m.venue && (
                      <p className="mt-2 inline-flex items-center gap-1 text-xs text-slate-400">
                        <MapPin className="h-3.5 w-3.5 shrink-0" /> {m.venue}
                      </p>
                    )}
                  </Link>
                ))}
              </div>
            </section>
          ))}
        </>
      )}
    </div>
  );
}
