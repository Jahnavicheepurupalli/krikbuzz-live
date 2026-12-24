import { useEffect, useState } from "react";
import { Shield, Play } from "lucide-react";
import { api } from "../api/client";

export default function AdminPage() {
  const [data, setData] = useState(null);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    api
      .get("/api/admin/dashboard")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.error || "Unable to load admin dashboard."));
  };

  useEffect(() => {
    load();
  }, []);

  const triggerBall = async () => {
    setMsg("");
    setError("");
    try {
      const res = await api.post("/api/matches/demo/simulate");
      setMsg(`Simulated delivery #${res.data.ball.seq}`);
      load();
    } catch (err) {
      setError(err.response?.data?.error || "Simulation failed.");
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-navy-700 bg-navy-900 p-6">
        <div className="flex items-center gap-2">
          <Shield className="h-6 w-6 text-pitch-400" />
          <h1 className="text-2xl font-bold text-white">Admin Dashboard</h1>
        </div>
        <button
          onClick={triggerBall}
          className="inline-flex items-center gap-1.5 rounded-xl bg-pitch-500 px-4 py-2 text-sm font-semibold text-navy-950 hover:bg-pitch-400"
        >
          <Play className="h-4 w-4" /> Simulate Next Ball
        </button>
      </div>

      {msg && (
        <div className="rounded-lg border border-pitch-500/40 bg-pitch-500/15 px-4 py-2 text-sm text-pitch-300">
          {msg}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/15 px-4 py-2 text-sm text-rose-300">
          {error}
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-navy-700 bg-navy-900 p-4">
              <p className="text-xs uppercase text-slate-400">Simulator</p>
              <p className="mt-1 text-xl font-bold text-pitch-400">
                {data.simulator_running ? "Running" : "Stopped"}
              </p>
            </div>
            <div className="rounded-xl border border-navy-700 bg-navy-900 p-4">
              <p className="text-xs uppercase text-slate-400">Connected WS</p>
              <p className="mt-1 text-xl font-bold text-white">{data.connected_clients}</p>
            </div>
            <div className="rounded-xl border border-navy-700 bg-navy-900 p-4">
              <p className="text-xs uppercase text-slate-400">Total Deliveries</p>
              <p className="mt-1 text-xl font-bold text-white">{data.total_deliveries}</p>
            </div>
            <div className="rounded-xl border border-navy-700 bg-navy-900 p-4">
              <p className="text-xs uppercase text-slate-400">Registered Users</p>
              <p className="mt-1 text-xl font-bold text-white">{data.total_users}</p>
            </div>
          </div>

          <div className="rounded-2xl border border-navy-700 bg-navy-900 p-6">
            <h2 className="text-lg font-bold text-white">Recent Users</h2>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-navy-700 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="py-2">Name</th>
                    <th className="py-2">Email</th>
                    <th className="py-2">Role</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-800">
                  {data.users.map((u) => (
                    <tr key={u.id}>
                      <td className="py-2 text-white">{u.name}</td>
                      <td className="py-2 text-slate-400">{u.email}</td>
                      <td className="py-2 capitalize text-pitch-400">{u.role}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
