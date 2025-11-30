// src/components/SatelliteFeed.jsx
import React, { useEffect, useState } from "react";
import api from "../api";

/**
 * SatelliteFeed
 * - Fetches recent claims from /claims
 * - Shows a lightweight list, loading + error states
 * - Polls every 5s to keep UI live
 */

export default function SatelliteFeed() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let mounted = true;

    async function load() {
      if (!mounted) return;
      setLoading(true);
      setError(null);
      try {
        const res = await api.get("/claims");
        // defensive: ensure we have an array
        const arr = Array.isArray(res?.data?.results) ? res.data.results : [];
        // take up to 8 most recent
        if (mounted) setItems(arr.slice(0, 8));
      } catch (e) {
        if (mounted) {
          setError("Failed to load feed.");
          setItems([]);
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }

    // initial load + interval
    load();
    const t = setInterval(load, 5000);

    return () => {
      mounted = false;
      clearInterval(t);
    };
  }, []);

  return (
    <div style={{ minWidth: 240 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <small style={{ color: "#aaa" }}>{loading ? "Loading…" : `Showing ${items.length} recent`}</small>
        <small style={{ color: "#9BB8D0", fontSize: 12 }}>Telemetry</small>
      </div>

      {error && <div style={{ color: "#ffbaba", marginBottom: 8 }}>{error}</div>}

      {loading ? (
        <div style={{ color: "#888" }}>Fetching live items…</div>
      ) : items.length === 0 ? (
        <p style={{ color: "#888", margin: 0 }}>No live satellite items.</p>
      ) : (
        items.map((it) => {
          const title = it?.title || "(no title)";
          const verdict = it?.verdict || "Unverified";
          const source = it?.source || "";
          const url = it?.url || "";

          return (
            <div key={it.id} style={{ padding: 8, borderBottom: "1px solid rgba(255,255,255,0.03)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                <div style={{ fontWeight: 600, fontSize: 13, lineHeight: "1.15" }}>{title}</div>
                <div style={{ color: verdict === "False" ? "#ff7676" : verdict === "Verified" ? "#8ad9a7" : "#ffd36b", fontWeight: 700 }}>
                  {verdict}
                </div>
              </div>

              <div style={{ marginTop: 6, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <div style={{ color: "#9BB8D0", fontSize: 12, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {source || "unknown source"}
                </div>

                {url ? (
                  <a
                    href={url}
                    target="_blank"
                    rel="noreferrer"
                    style={{ color: "#4DD7E5", fontSize: 12, textDecoration: "none" }}
                    title="Open original article"
                  >
                    Source ↗
                  </a>
                ) : (
                  <span style={{ color: "#666", fontSize: 12 }}>—</span>
                )}
              </div>
            </div>
          );
        })
      )}
    </div>
  );
}
