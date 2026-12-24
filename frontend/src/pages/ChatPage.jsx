import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Send, Users, MessageCircle } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useMatchSocket } from "../hooks/useMatchSocket";
import StatusBadge from "../components/StatusBadge";

const AVATAR_COLORS = [
  "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  "bg-sky-500/20 text-sky-300 border-sky-500/40",
  "bg-amber-500/20 text-amber-300 border-amber-500/40",
  "bg-violet-500/20 text-violet-300 border-violet-500/40",
  "bg-rose-500/20 text-rose-300 border-rose-500/40",
];

function getInitials(name = "Fan") {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("") || "F";
}

function getAvatarColor(name = "") {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) | 0;
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length];
}

export default function ChatPage() {
  const { user } = useAuth();
  const [messages, setMessages] = useState([]);
  const [onlineCount, setOnlineCount] = useState(0);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    api
      .get("/api/matches/community/chat")
      .then((res) => {
        setMessages(res.data.messages || []);
        if (typeof res.data.online_count === "number") {
          setOnlineCount(res.data.online_count);
        }
      })
      .catch(() => setError("Unable to load chat history."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleChat = useCallback((msg) => {
    if (!msg) return;
    setMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]));
  }, []);

  const { status } = useMatchSocket("community", 0, { onChat: handleChat });

  const handleSend = async (e) => {
    e.preventDefault();
    const cleaned = text.trim();
    if (!cleaned) return;
    setError("");
    setSending(true);
    try {
      const res = await api.post("/api/matches/community/chat", { text: cleaned });
      handleChat(res.data.message);
      setText("");
    } catch (err) {
      setError(err.response?.data?.error || "Message could not be sent. Please try again.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-6">
      <div className="flex h-[74vh] flex-col overflow-hidden rounded-2xl border border-navy-700 bg-navy-900 shadow-2xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-700 bg-navy-900/95 px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-pitch-500/20 text-pitch-400">
              <MessageCircle className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Fan Chat</h1>
              <p className="text-xs text-slate-400">Live cricket community</p>
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            {onlineCount > 0 && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-navy-700 bg-navy-950 px-2.5 py-1 text-xs text-slate-300">
                <Users className="h-3.5 w-3.5 text-pitch-400" />
                {onlineCount} online
              </span>
            )}
            <StatusBadge status={status} />
          </div>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto bg-navy-950/40 px-4 py-4 sm:px-5">
          {loading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((n) => (
                <div key={n} className="h-14 animate-pulse rounded-xl bg-navy-800/70" />
              ))}
            </div>
          ) : messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <MessageCircle className="h-8 w-8 text-slate-600" />
              <p className="mt-2 text-sm text-slate-400">
                No messages yet. Start the cricket conversation!
              </p>
            </div>
          ) : (
            messages.map((m) => {
              const isOwn = user && m.user_id === user.id;
              return (
                <div
                  key={m.id}
                  className={`flex items-start gap-2.5 ${isOwn ? "flex-row-reverse" : ""}`}
                >
                  <div
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border text-xs font-bold ${getAvatarColor(
                      m.username
                    )}`}
                    title={m.username}
                  >
                    {getInitials(m.username)}
                  </div>
                  <div
                    className={`max-w-[78%] rounded-2xl border px-3.5 py-2.5 ${
                      isOwn
                        ? "border-pitch-500/40 bg-pitch-500/15 text-slate-100"
                        : "border-navy-800 bg-navy-900 text-slate-200"
                    }`}
                  >
                    <div className="flex items-center gap-2 text-[11px]">
                      <span className="font-semibold text-pitch-400">
                        {isOwn ? "You" : m.username}
                      </span>
                      <span className="text-slate-500">
                        {m.created_at
                          ? new Date(m.created_at).toLocaleTimeString([], {
                              hour: "2-digit",
                              minute: "2-digit",
                            })
                          : ""}
                      </span>
                    </div>
                    <p className="mt-0.5 break-words text-sm leading-relaxed">
                      {m.text || m.message}
                    </p>
                  </div>
                </div>
              );
            })
          )}
          <div ref={endRef} />
        </div>

        <div className="border-t border-navy-700 bg-navy-900 p-4">
          {error && (
            <div className="mb-2.5 rounded-lg border border-rose-500/40 bg-rose-500/15 px-3 py-1.5 text-xs text-rose-300">
              {error}
            </div>
          )}
          {!user ? (
            <p className="py-1 text-center text-sm text-slate-400">
              Please{" "}
              <Link to="/login" className="font-semibold text-pitch-400 hover:underline">
                login
              </Link>{" "}
              to join the live fan chat.
            </p>
          ) : (
            <form onSubmit={handleSend} className="flex gap-2">
              <input
                type="text"
                value={text}
                onChange={(e) => setText(e.target.value)}
                maxLength={500}
                placeholder="Type a message..."
                aria-label="Chat message"
                className="flex-1 rounded-xl border border-navy-700 bg-navy-950 px-4 py-2.5 text-sm text-white outline-none transition focus:border-pitch-500"
              />
              <button
                type="submit"
                disabled={sending || !text.trim()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-pitch-500 px-5 py-2.5 text-sm font-semibold text-navy-950 transition hover:bg-pitch-400 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                <span className="hidden sm:inline">{sending ? "Sending" : "Send"}</span>
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
