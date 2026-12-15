"use client";

import React, { useEffect, useRef, useState } from "react";
import { Pause, Play, RotateCcw } from "lucide-react";

interface RepoFileNode {
  path: string;
  framework: string;
  routes: string;
  status: "flagged" | "clean";
  ruleId: string;
  summary: string;
  code: string;
}

const DEMO_FILES: RepoFileNode[] = [
  {
    path: "routes/orders.js",
    framework: "Express",
    routes: "POST /api/orders",
    status: "flagged",
    ruleId: "KR-V01",
    summary: "State-changing POST handler missing authentication middleware.",
    code: `router.post('/api/orders', async (req, res) => {\n  const order = await db.orders.create(req.body);\n  return res.status(201).json(order);\n});`,
  },
  {
    path: "routes/invoices.js",
    framework: "Express",
    routes: "GET /api/invoices/:id",
    status: "flagged",
    ruleId: "KR-V02",
    summary: "Query filters by :id without comparing ownerId to req.user.id.",
    code: `router.get('/api/invoices/:id', auth, async (req, res) => {\n  const inv = await db.invoices.findById(req.params.id);\n  return res.json(inv);\n});`,
  },
  {
    path: "config/payment.js",
    framework: "Config",
    routes: "Static Secret",
    status: "flagged",
    ruleId: "KR-V05",
    summary: "High-entropy API secret literal detected in tracked source file.",
    code: `export const paymentConfig = {\n  providerKey: "<REDACTED_SECRET_LITERAL>",\n  mode: "live",\n};`,
  },
  {
    path: "middleware/auth.js",
    framework: "Middleware",
    routes: "Guard Verified",
    status: "clean",
    ruleId: "PASS",
    summary: "Verifies JWT signature and attaches req.user before next().",
    code: `export function requireAuth(req, res, next) {\n  req.user = verifySessionToken(req.headers.authorization);\n  return next();\n}`,
  },
];

export function RepoScanVisualizer() {
  const demo = useRef<HTMLDivElement>(null);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setPlaying(false);
      return;
    }
    const timer = setInterval(() => {
      setSelectedIdx((prev) => (prev + 1) % DEMO_FILES.length);
    }, 2200);
    return () => clearInterval(timer);
  }, [playing]);

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) setPlaying(false);
    });
    if (demo.current) observer.observe(demo.current);
    return () => observer.disconnect();
  }, []);

  const active = DEMO_FILES[selectedIdx];

  return (
    <div
      ref={demo} className="card repo-demo"
      style={{
        padding: 0,
        overflow: "hidden",
        border: "1px solid var(--line)",
        backgroundColor: "var(--surface)",
      }}
      aria-label="Interactive repository file scan demonstration"
    >
      {/* Top Bar */}
      <div
        style={{
          padding: "10px 16px",
          backgroundColor: "var(--sunken)",
          borderBottom: "1px solid var(--line)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "8px",
        }}
      >
        <div style={{ fontFamily: "var(--font-mono)", fontSize: "12px", color: "var(--text-2)" }}>
          <strong style={{ color: "var(--text)" }}>Sample files</strong> · synthetic example
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          <button
            type="button"
            data-play="" onClick={() => setPlaying((p) => !p)}
            className="btn btn-secondary"
            style={{ fontSize: "12px", padding: "4px 10px" }}
          >
            {playing ? <Pause size={13} aria-hidden="true" /> : <Play size={13} aria-hidden="true" />}
            <span>{playing ? "Pause" : "Auto-scan"}</span>
          </button>
          <button
            type="button"
            onClick={() => {
              setPlaying(false);
              setSelectedIdx(0);
            }}
            aria-label="Reset demo"
            className="btn btn-secondary"
            style={{ fontSize: "12px", padding: "4px 8px" }}
          >
            <RotateCcw size={13} aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* Split File Tree + Code View */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
        }}
      >
        {/* Left File Tree */}
        <div
          style={{
            borderRight: "1px solid var(--line)",
            borderBottom: "1px solid var(--line)",
            padding: "12px",
            display: "flex",
            flexDirection: "column",
            gap: "6px",
          }}
        >
          <div style={{ fontFamily: "var(--font-mono)", fontSize: "11px", color: "var(--muted)", marginBottom: "4px" }}>
            REPOSITORY FILES ({DEMO_FILES.length})
          </div>
          {DEMO_FILES.map((file, idx) => {
            const isSelected = idx === selectedIdx;
            return (
              <button
                key={file.path} aria-pressed={isSelected}
                type="button"
                onClick={() => {
                  setPlaying(false);
                  setSelectedIdx(idx);
                }}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: "8px",
                  padding: "8px 10px",
                  borderRadius: "var(--radius-control)",
                  border: isSelected ? "1px solid var(--accent)" : "1px solid transparent",
                  backgroundColor: isSelected ? "var(--sunken)" : "transparent",
                  color: "var(--text)",
                  cursor: "pointer",
                  textAlign: "left",
                  fontFamily: "var(--font-mono)",
                  fontSize: "12px",
                }}
              >
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {file.path}
                </span>
                <span
                  style={{
                    fontSize: "11px",
                    fontWeight: 600,
                    padding: "2px 6px",
                    borderRadius: "var(--radius-label)",
                    backgroundColor: file.status === "flagged" ? "var(--sev-critical-bg)" : "var(--status-fixed-bg)",
                    color: file.status === "flagged" ? "var(--sev-critical)" : "var(--status-fixed)",
                    flexShrink: 0,
                  }}
                >
                  {file.ruleId}
                </span>
              </button>
            );
          })}
        </div>

        {/* Right AST Output */}
        <div style={{ padding: "14px 16px", display: "flex", flexDirection: "column", gap: "10px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "6px" }}>
            <span style={{ fontFamily: "var(--font-mono)", fontSize: "12px", fontWeight: 600, color: "var(--accent-text)" }}>
              {active.routes}
            </span>
            <span style={{ fontFamily: "var(--font-mono)", fontSize: "11px", color: "var(--muted)" }}>
              {active.framework}
            </span>
          </div>
          <p style={{ fontSize: "13px", color: "var(--text-2)", margin: 0, lineHeight: 1.5 }}>
            {active.summary}
          </p>
          <pre tabIndex={0}
            style={{
              margin: 0,
              padding: "10px 12px",
              backgroundColor: "var(--sunken)",
              border: "1px solid var(--line)",
              borderRadius: "var(--radius-control)",
              fontFamily: "var(--font-mono)",
              fontSize: "11px",
              lineHeight: 1.5,
              color: "var(--text)",
              overflowX: "auto",
            }}
          >
            <code>{active.code}</code>
          </pre>
        </div>
      </div>
    </div>
  );
}
