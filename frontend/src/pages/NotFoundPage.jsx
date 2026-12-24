import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="mx-auto max-w-lg px-4 py-20 text-center">
      <p className="text-6xl font-extrabold text-pitch-400">404</p>
      <h1 className="mt-3 text-2xl font-bold text-white">Page not found</h1>
      <p className="mt-2 text-sm text-slate-400">That delivery went straight to the boundary.</p>
      <Link
        to="/live"
        className="mt-6 inline-block rounded-xl bg-pitch-500 px-5 py-2.5 text-sm font-semibold text-navy-950 hover:bg-pitch-400"
      >
        Back to Live Matches
      </Link>
    </div>
  );
}
