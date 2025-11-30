// src/App.jsx
import React, { useState, useEffect } from "react";
import SatelliteFeed from "./components/SatelliteFeed"; // make sure folder is `components` (lowercase)
import api from "./api";
import "./index.css";
import logo from "./assets/logo.jpg";

/**
 * Clean sci-fi dashboard (no 3D).
 * Keeps your existing UI structure, static background via CSS.
 */

export default function App() {
  const [claim, setClaim] = useState("");
  const [data, setData] = useState({ verdict: null, explanation: "", mood: "calm" });
  const [loading, setLoading] = useState(false);
  const [fakeNews, setFakeNews] = useState([]);
  const [scanResults, setScanResults] = useState([]);
  const [queuedId, setQueuedId] = useState(null);

  useEffect(() => {
    loadFakeNews();
  }, []);

  async function loadFakeNews() {
    try {
      const res = await api.get("/recent_fake_news");
      setFakeNews(Array.isArray(res.data?.results) ? res.data.results : []);
    } catch (e) {
      console.error("loadFakeNews:", e);
      setFakeNews([]);
    }
  }

  // submit claim on Enter
  const handleSearch = async (e) => {
    if (e.key !== "Enter" || !claim.trim()) return;
    setLoading(true);
    setData({ verdict: null, explanation: "", mood: "thinking" });

    try {
      const res = await api.post("/analyze", { claim });
      const body = res.data || {};
      if (body.verdict) {
        setData({
          verdict: body.verdict,
          explanation: body.explanation || "",
          mood: String(body.verdict).toLowerCase() === "false" ? "spikey" : "calm",
        });
      } else if (body.id) {
        setQueuedId(body.id);
        setData({ verdict: "Queued", explanation: "Queued for processing...", mood: "thinking" });
        // Option: poll /claims externally to pick up result if backend queues it.
      } else {
        setData({ verdict: "Unverified", explanation: body.raw || "No explanation", mood: "calm" });
      }
      // refresh feeds after analyze (optional)
      loadFakeNews();
    } catch (err) {
      console.error("analyze error:", err);
      setData({
        verdict: "ERROR",
        explanation: err?.response?.data?.error || "Connection or processing error.",
        mood: "spikey",
      });
    } finally {
      setLoading(false);
    }
  };

  // run full site scan
  const runGlobalScan = async () => {
    setLoading(true);
    setScanResults([]);
    try {
      const res = await api.get("/collect_and_analyze");
      const items = Array.isArray(res.data?.results) ? res.data.results : (Array.isArray(res.data) ? res.data : []);
      setScanResults(items);
      // refresh fake feed too (some False items may now exist)
      loadFakeNews();
    } catch (err) {
      console.error("collect_and_analyze:", err);
      setScanResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="main-wrapper simple-bg">
      <div className="top-left-logo">
        <img src={logo} alt="Yatharth Logo" />
      </div>

      <div className="content-scroll-layer">
        <section className="hero-section">
          <header>
            <h1>YATHARTH</h1>
            <p>THE ORB OF CLARITY</p>
          </header>

          <div className="search-container">
            <input
              type="text"
              placeholder="Enter a rumor to consult the Orb..."
              value={claim}
              onChange={(e) => setClaim(e.target.value)}
              onKeyDown={handleSearch}
              disabled={loading && !queuedId}
            />
          </div>

          <div style={{ marginTop: "12px", zIndex: 10 }}>
            <button className="scan-btn" onClick={runGlobalScan} disabled={loading}>
              {loading ? "SCANNING..." : "🌍 RUN REAL-TIME GLOBAL SCAN"}
            </button>
          </div>

          {data.verdict && (
            <div className={`result-card ${data.mood || "calm"}`} style={{ marginTop: 20 }}>
              <h2>{(data.verdict || "Unknown").toString().toUpperCase()}</h2>
              <p>{data.explanation || "No explanation returned."}</p>
              {data.source && <p className="muted"><b>Source:</b> {data.source}</p>}
            </div>
          )}

          <div className="scroll-indicator">
            <p>▼ LIVE INTELLIGENCE FEED ▼</p>
          </div>
        </section>

        <section className="feed-section">
          <h2>GLOBAL MONITORING STATION</h2>

          <div className="dashboard">
            <div className="dash-card">
              <h3>🔥 Recent Flagged (Live)</h3>
              {fakeNews.length === 0 ? (
                <p style={{ color: "#888" }}>No items yet.</p>
              ) : (
                fakeNews.map((f, idx) => (
                  <div key={idx} className="fake-item">
                    <p style={{ margin: 0, fontWeight: 600 }}>{f.title}</p>
                    <div style={{ display: "flex", gap: 12, marginTop: 6 }}>
                      {f.source && <span style={{ color: "#9BB8D0" }}>{f.source}</span>}
                      {f.url && <a href={f.url} target="_blank" rel="noreferrer">View Source</a>}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="dash-card">
              <h3>🔎 Global Scan Results</h3>
              {scanResults.length === 0 ? (
                <p style={{ color: "#888" }}>{loading ? "Scanning..." : "No scan results yet."}</p>
              ) : (
                scanResults.map((it, idx) => (
                  <div key={idx} className="fake-item">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <p style={{ margin: 0, fontWeight: 600 }}>{it.title}</p>
                      <span style={{ color: it.verdict === "False" ? "#ff7676" : it.verdict === "True" ? "#8ad9a7" : "#ffd36b" }}>
                        {it.verdict || "?"}
                      </span>
                    </div>

                    <div style={{ marginTop: 6, display: "flex", gap: 12 }}>
                      {it.source && <span style={{ color: "#9BB8D0", fontSize: 12 }}>{it.source}</span>}
                      {it.url && <a href={it.url} target="_blank" rel="noreferrer">Source</a>}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="dash-card wide">
              <h3>🛰 Live Satellite Feed</h3>
              <p style={{ color: "#9BB8D0" }}>Real-time monitoring and telemetry.</p>
              <div style={{ marginTop: 12 }}>
                <SatelliteFeed />
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
