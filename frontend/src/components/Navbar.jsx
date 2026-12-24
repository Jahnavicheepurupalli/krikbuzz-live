import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Menu, X, Radio, LogOut, Shield } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const navItems = [
  { to: "/", label: "Home" },
  { to: "/live", label: "Matches" },
  { to: "/schedule", label: "Schedule" },
  { to: "/scorecard", label: "Scorecard" },
  { to: "/predictions", label: "Predictions" },
  { to: "/leaderboard", label: "Leaderboard" },
  { to: "/chat", label: "Chat" },
  { to: "/ask-ai", label: "Ask AI" },
];

export default function Navbar() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    setOpen(false);
    navigate("/");
  };

  const linkClass = ({ isActive }) =>
    `px-3 py-2 rounded-lg text-sm font-medium transition ${
      isActive
        ? "bg-pitch-500/20 text-pitch-400"
        : "text-slate-300 hover:text-white hover:bg-navy-800"
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-navy-700/80 bg-navy-900/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold tracking-tight text-white">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-pitch-500 text-navy-950">
            <Radio className="h-4 w-4" />
          </span>
          Krikbuzz <span className="text-pitch-400">Live</span>
        </Link>

        <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
          {navItems.map((item) => (
            <NavLink key={item.to} to={item.to} className={linkClass} end={item.to === "/"}>
              {item.label}
            </NavLink>
          ))}
          {user?.role === "admin" && (
            <NavLink to="/admin" className={linkClass}>
              <span className="flex items-center gap-1">
                <Shield className="h-3.5 w-3.5" /> Admin
              </span>
            </NavLink>
          )}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          {user ? (
            <>
              <Link
                to="/profile"
                className="rounded-lg px-3 py-2 text-sm text-slate-200 hover:bg-navy-800"
              >
                {user.name}
              </Link>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1 rounded-lg border border-navy-700 px-3 py-2 text-sm text-slate-300 hover:bg-navy-800 hover:text-white"
              >
                <LogOut className="h-4 w-4" /> Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="rounded-lg px-3 py-2 text-sm text-slate-200 hover:bg-navy-800">
                Login
              </Link>
              <Link
                to="/signup"
                className="rounded-lg bg-pitch-500 px-4 py-2 text-sm font-semibold text-navy-950 hover:bg-pitch-400"
              >
                Sign Up
              </Link>
            </>
          )}
        </div>

        <button
          className="rounded-lg p-2 text-slate-300 hover:bg-navy-800 md:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle menu"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-navy-700 bg-navy-900 px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setOpen(false)}
                className={linkClass}
                end={item.to === "/"}
              >
                {item.label}
              </NavLink>
            ))}
            {user?.role === "admin" && (
              <NavLink to="/admin" onClick={() => setOpen(false)} className={linkClass}>
                Admin Dashboard
              </NavLink>
            )}
            <hr className="my-2 border-navy-700" />
            {user ? (
              <>
                <Link to="/profile" onClick={() => setOpen(false)} className="px-3 py-2 text-sm text-slate-200">
                  Profile ({user.name})
                </Link>
                <button onClick={handleLogout} className="px-3 py-2 text-left text-sm text-rose-400">
                  Logout
                </button>
              </>
            ) : (
              <>
                <Link to="/login" onClick={() => setOpen(false)} className="px-3 py-2 text-sm text-slate-200">
                  Login
                </Link>
                <Link to="/signup" onClick={() => setOpen(false)} className="px-3 py-2 text-sm font-semibold text-pitch-400">
                  Sign Up
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
