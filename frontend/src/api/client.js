import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "";

export const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("kb_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function getWsUrl(matchId = "community", since = 0) {
  const configured = import.meta.env.VITE_WS_URL;
  if (configured) {
    const clean = configured.replace(/\/$/, "");
    return `${clean}/ws?matchId=${encodeURIComponent(matchId)}&since=${since}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws?matchId=${encodeURIComponent(matchId)}&since=${since}`;
}
