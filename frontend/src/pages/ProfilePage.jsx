import { User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function ProfilePage() {
  const { user } = useAuth();
  if (!user) return null;

  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6 shadow-xl">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-pitch-500/20 text-pitch-400">
            <User className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">{user.name}</h1>
            <p className="text-sm text-slate-400">{user.email}</p>
          </div>
        </div>
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-navy-800 bg-navy-950 p-4">
            <p className="text-xs uppercase text-slate-400">Role</p>
            <p className="mt-1 font-semibold capitalize text-pitch-400">{user.role}</p>
          </div>
          <div className="rounded-xl border border-navy-800 bg-navy-950 p-4">
            <p className="text-xs uppercase text-slate-400">Member Since</p>
            <p className="mt-1 font-semibold text-white">
              {user.created_at ? new Date(user.created_at).toLocaleDateString() : "—"}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
