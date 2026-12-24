import { Link } from "react-router-dom";
import { Radio, Calendar, Trophy, MessageSquare, Sparkles, ArrowRight } from "lucide-react";

const features = [
  {
    icon: Radio,
    title: "Live Match Scores",
    desc: "Real-time cricket scores, innings, overs, and match status from CricketData.",
  },
  {
    icon: Calendar,
    title: "IST Fixtures & Schedule",
    desc: "Today's, tomorrow's, and upcoming matches organized by date in Indian Standard Time.",
  },
  {
    icon: Trophy,
    title: "Over Predictions",
    desc: "Predict upcoming over runs (0–5, 6–10, 11+), earn points, and climb the leaderboard.",
  },
  {
    icon: MessageSquare,
    title: "Real-Time Fan Chat",
    desc: "Join fellow cricket fans live with instant messaging and persistent chat history.",
  },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-12">
      <section className="rounded-3xl border border-navy-700 bg-gradient-to-br from-navy-900 via-navy-800 to-navy-950 p-8 shadow-2xl md:p-14">
        <div className="inline-flex items-center gap-2 rounded-full border border-pitch-500/40 bg-pitch-500/15 px-3 py-1 text-xs font-semibold text-pitch-400">
          <span className="h-2 w-2 animate-pulse rounded-full bg-pitch-400" />
          LIVE CRICKET & AI MATCH CENTRE
        </div>
        <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white md:text-6xl">
          Every Match. <span className="text-pitch-400">Live.</span> Powered by AI.
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-300">
          Follow real cricket matches, browse IST schedules, chat live with fans, predict overs,
          and ask grounded AI questions about the game.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            to="/live"
            className="inline-flex items-center gap-2 rounded-xl bg-pitch-500 px-6 py-3 font-semibold text-navy-950 transition hover:bg-pitch-400"
          >
            Live Matches <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/schedule"
            className="inline-flex items-center gap-2 rounded-xl border border-navy-700 bg-navy-900 px-6 py-3 font-semibold text-white transition hover:border-pitch-500/60"
          >
            <Calendar className="h-4 w-4 text-pitch-400" /> Fixtures & Schedule
          </Link>
          <Link
            to="/ask-ai"
            className="inline-flex items-center gap-2 rounded-xl border border-navy-700 bg-navy-900 px-6 py-3 font-semibold text-white transition hover:border-pitch-500/60"
          >
            <Sparkles className="h-4 w-4 text-pitch-400" /> Ask AI
          </Link>
        </div>
      </section>

      <section className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {features.map((f) => {
          const Icon = f.icon;
          return (
            <div
              key={f.title}
              className="rounded-2xl border border-navy-700/80 bg-navy-900/80 p-5 shadow-lg transition hover:border-pitch-500/40"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-pitch-500/15 text-pitch-400">
                <Icon className="h-5 w-5" />
              </div>
              <h2 className="mt-4 font-semibold text-white">{f.title}</h2>
              <p className="mt-1.5 text-sm text-slate-400">{f.desc}</p>
            </div>
          );
        })}
      </section>
    </div>
  );
}
