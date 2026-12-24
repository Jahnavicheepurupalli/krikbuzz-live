export default function StatusBadge({ status }) {
  const map = {
    connected: "bg-pitch-500/20 text-pitch-400 border-pitch-500/40",
    connecting: "bg-amber-500/20 text-amber-300 border-amber-500/40",
    reconnecting: "bg-rose-500/20 text-rose-300 border-rose-500/40",
  };
  const label = {
    connected: "LIVE",
    connecting: "CONNECTING",
    reconnecting: "RECONNECTING",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
        map[status] || map.connecting
      }`}
    >
      <span
        className={`h-2 w-2 rounded-full ${
          status === "connected" ? "animate-pulse bg-pitch-400" : "bg-current"
        }`}
      />
      {label[status] || status.toUpperCase()}
    </span>
  );
}
