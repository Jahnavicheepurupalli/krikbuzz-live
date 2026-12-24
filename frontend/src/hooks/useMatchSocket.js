import { useEffect, useRef, useState } from "react";
import { getWsUrl } from "../api/client";

export function useMatchSocket(matchId, initialSince = 0, { onBall, onCommentary, onChat } = {}) {
  const [status, setStatus] = useState("connecting");
  const lastSeqRef = useRef(initialSince);
  const callbacksRef = useRef({ onBall, onCommentary, onChat });
  callbacksRef.current = { onBall, onCommentary, onChat };

  useEffect(() => {
    lastSeqRef.current = initialSince;
  }, [initialSince]);

  useEffect(() => {
    if (!matchId) {
      setStatus("connected");
      return;
    }
    let ws = null;
    let connectTimer = null;
    let reconnectTimer = null;
    let unmounted = false;
    let retryDelay = 1000;

    const connect = () => {
      if (unmounted) return;
      setStatus("connecting");
      ws = new WebSocket(getWsUrl(matchId, lastSeqRef.current));

      ws.onopen = () => {
        if (unmounted) return;
        setStatus("connected");
        retryDelay = 1000;
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === "ball") {
            if (typeof data.seq === "number" && data.seq > lastSeqRef.current) {
              lastSeqRef.current = data.seq;
              callbacksRef.current.onBall?.(data);
            }
          } else if (data.type === "commentary") {
            callbacksRef.current.onCommentary?.(data);
          } else if (data.type === "chat") {
            callbacksRef.current.onChat?.(data.message);
          }
        } catch {
          // Ignore malformed frames
        }
      };

      ws.onclose = () => {
        if (unmounted) return;
        setStatus("reconnecting");
        reconnectTimer = setTimeout(connect, retryDelay);
        retryDelay = Math.min(retryDelay * 1.5, 10000);
      };

      ws.onerror = () => {
        ws?.close();
      };
    };

    // Slight delay avoids aborting the WS handshake during React StrictMode dev remount
    connectTimer = setTimeout(connect, 50);
    return () => {
      unmounted = true;
      clearTimeout(connectTimer);
      clearTimeout(reconnectTimer);
      if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
        ws.close();
      }
    };
  }, [matchId]);

  return { status, lastSeqRef };
}
