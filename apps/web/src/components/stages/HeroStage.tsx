"use client";

import React, { useState } from "react";
import { WindowFrame } from "../WindowFrame";

interface SampleFinding {
  id: string;
  title: string;
  location: string;
  confidenceLabel: string;
  confidenceConfirmed: boolean;
  severityLabel: string;
  severityClass: string;
  filePath: string;
  snippet: string;
  replayTitle: string;
  requestLabel: string;
  requestValue: string;
  responseLabel: string;
  responseValue: string;
}

const SAMPLE_FINDINGS: SampleFinding[] = [
  {
    id: "KR-V01",
    title: "State-changing route without authentication",
    location: "POST /api/orders routes/orders.js:42",
    confidenceLabel: "Confirmed by test",
    confidenceConfirmed: true,
    severityLabel: "▲ HIGH",
    severityClass: "badge-high",
    filePath: "routes/orders.js:42",
    snippet: `router.post('/orders', async (req, res) => {
  // Missing requireAuth middleware
  const order = await db.orders.create(req.body);
  return res.json(order);
});`,
    replayTitle: "Sandbox Replay Execution",
    requestLabel: "REQUEST (No Auth)",
    requestValue: "POST /api/orders",
    responseLabel: "RESPONSE 200 OK",
    responseValue: '{"order_id": 9812}',
  },
  {
    id: "KR-V05",
    title: "Hardcoded Stripe secret key in repository file",
    location: "config/payment.js:14",
    confidenceLabel: "Confirmed",
    confidenceConfirmed: true,
    severityLabel: "◆ CRITICAL",
    severityClass: "badge-critical",
    filePath: "config/payment.js:14",
    snippet: `export const stripeConfig = {
  // Secret literal committed to source
  secretKey: "<REDACTED_SECRET_KEY>",
  webhookTolerance: 300,
};`,
    replayTitle: "Static Entropy & Rule Match",
    requestLabel: "AST RULE",
    requestValue: "high_entropy_literal",
    responseLabel: "EXPOSURE RISK",
    responseValue: "Secret in repo",
  },
  {
    id: "KR-V08",
    title: "SQL injection via unescaped string concatenation",
    location: "GET /api/products/search services/db.js:88",
    confidenceLabel: "Likely",
    confidenceConfirmed: false,
    severityLabel: "◆ CRITICAL",
    severityClass: "badge-critical",
    filePath: "services/db.js:88",
    snippet: `const q = req.query.q;
const sql = \`SELECT * FROM products WHERE name LIKE '%\${q}%'\`;
return db.query(sql); // Unparameterized`,
    replayTitle: "Sandbox Error-Leak Probe",
    requestLabel: "PROBE (q=' OR 1=1)",
    requestValue: "GET /api/products/search",
    responseLabel: "SQL ERROR 500",
    responseValue: "syntax error near '''",
  },
  {
    id: "KR-V10",
    title: "Permissive CORS wildcard with credentials allowed",
    location: "ALL /api/* server.js:29",
    confidenceLabel: "Confirmed",
    confidenceConfirmed: true,
    severityLabel: "● MEDIUM",
    severityClass: "badge-medium",
    filePath: "server.js:29",
    snippet: `app.use(cors({
  origin: true,        // Reflects arbitrary Origin
  credentials: true,   // Allows session cookies
}));`,
    replayTitle: "CORS Origin Reflection Probe",
    requestLabel: "ORIGIN HEADER",
    requestValue: "https://untrusted.test",
    responseLabel: "ALLOW-ORIGIN",
    responseValue: "Reflected + Creds",
  },
];

export function HeroStage() {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const active = SAMPLE_FINDINGS[selectedIdx];

  return (
    <div className="hero-stage-container">
      <div className="hero-stage-bleed" style={{ position: "relative" }}>
        {/* Main Report Window */}
        <WindowFrame
          path="app.kairo.dev/projects/acme-storefront-api/scans/scn_98b2c4"
          style={{
            backgroundColor: "var(--surface)",
            border: "1px solid var(--line)",
            width: "100%",
            boxShadow: "none",
          }}
        >
          <div style={{ padding: "20px 24px" }}>
            {/* Header info bar */}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: "12px",
                borderBottom: "1px solid var(--line)",
                paddingBottom: "14px",
                marginBottom: "16px",
              }}
            >
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                  <span style={{ fontSize: "15px", fontWeight: 600, color: "var(--text)" }}>
                    acme-storefront-api
                  </span>
                  <span style={{ fontFamily: "var(--font-mono)", fontSize: "12px", color: "var(--muted)" }}>
                    scn_98b2c4
                  </span>
                </div>
                <div style={{ fontSize: "13px", color: "var(--text-2)", marginTop: "2px" }}>
                  Audit completed in 42s with 3 analysis layers
                </div>
              </div>
              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                <span
                  style={{
                    fontSize: "12px",
                    fontFamily: "var(--font-mono)",
                    padding: "4px 8px",
                    backgroundColor: "var(--sunken)",
                    border: "1px solid var(--line)",
                    borderRadius: "var(--radius-control)",
                    color: "var(--text-2)",
                  }}
                >
                  Branch: main
                </span>
                <span
                  style={{
                    fontSize: "12px",
                    fontFamily: "var(--font-mono)",
                    padding: "4px 8px",
                    backgroundColor: "var(--accent-tint)",
                    border: "1px solid var(--accent)",
                    borderRadius: "var(--radius-control)",
                    color: "var(--accent-text)",
                    fontWeight: 600,
                  }}
                >
                  Export: SARIF / PDF
                </span>
              </div>
            </div>

            {/* Metric Overview Counters */}
            <div className="hero-metrics-grid">
              <div
                style={{
                  padding: "10px 14px",
                  backgroundColor: "var(--sunken)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                }}
              >
                <div style={{ fontSize: "11px", fontFamily: "var(--font-mono)", color: "var(--muted)", textTransform: "uppercase" }}>
                  CRITICAL
                </div>
                <div style={{ fontSize: "22px", fontWeight: 700, color: "var(--sev-critical)", fontFamily: "var(--font-mono)" }}>
                  2
                </div>
              </div>

              <div
                style={{
                  padding: "10px 14px",
                  backgroundColor: "var(--sunken)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                }}
              >
                <div style={{ fontSize: "11px", fontFamily: "var(--font-mono)", color: "var(--muted)", textTransform: "uppercase" }}>
                  HIGH
                </div>
                <div style={{ fontSize: "22px", fontWeight: 700, color: "var(--sev-high)", fontFamily: "var(--font-mono)" }}>
                  1
                </div>
              </div>

              <div
                style={{
                  padding: "10px 14px",
                  backgroundColor: "var(--sunken)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                }}
              >
                <div style={{ fontSize: "11px", fontFamily: "var(--font-mono)", color: "var(--muted)", textTransform: "uppercase" }}>
                  MEDIUM
                </div>
                <div style={{ fontSize: "22px", fontWeight: 700, color: "var(--sev-medium)", fontFamily: "var(--font-mono)" }}>
                  1
                </div>
              </div>

              <div
                style={{
                  padding: "10px 14px",
                  backgroundColor: "var(--sunken)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                }}
              >
                <div style={{ fontSize: "11px", fontFamily: "var(--font-mono)", color: "var(--muted)", textTransform: "uppercase" }}>
                  ROUTES SCANNED
                </div>
                <div style={{ fontSize: "22px", fontWeight: 700, color: "var(--text)", fontFamily: "var(--font-mono)" }}>
                  28
                </div>
              </div>
            </div>

            {/* Interactive Findings List */}
            <div role="listbox" aria-label="Sample audit findings" style={{ display: "flex", flexDirection: "column", gap: "8px", paddingBottom: "16px" }}>
              {SAMPLE_FINDINGS.map((f, idx) => {
                const isSelected = idx === selectedIdx;
                return (
                  <button
                    key={f.id}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onClick={() => setSelectedIdx(idx)}
                    style={{
                      width: "100%",
                      padding: "10px 14px",
                      backgroundColor: isSelected ? "var(--sunken)" : "var(--surface)",
                      border: isSelected ? "1px solid var(--accent)" : "1px solid var(--line)",
                      borderRadius: "var(--radius-control)",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      flexWrap: "wrap",
                      gap: "8px",
                      cursor: "pointer",
                      textAlign: "left",
                      transition: "border-color var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease)",
                    }}
                  >
                    <div style={{ minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                        <span style={{ fontFamily: "var(--font-mono)", fontSize: "12px", color: "var(--accent-text)", fontWeight: 600 }}>
                          {f.id}
                        </span>
                        <span style={{ fontSize: "13px", fontWeight: 600, color: "var(--text)" }}>
                          {f.title}
                        </span>
                      </div>
                      <div style={{ fontFamily: "var(--font-mono)", fontSize: "12px", color: "var(--muted)", marginTop: "2px", wordBreak: "break-word" }}>
                        {f.location}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: "6px", alignItems: "center", flexShrink: 0 }}>
                      <span
                        style={{
                          fontFamily: "var(--font-mono)",
                          fontSize: "11px",
                          padding: "2px 6px",
                          backgroundColor: f.confidenceConfirmed ? "var(--accent-tint)" : "var(--sunken)",
                          color: f.confidenceConfirmed ? "var(--accent-text)" : "var(--text-2)",
                          border: f.confidenceConfirmed ? "1px solid var(--accent)" : "1px solid var(--line)",
                          borderRadius: "var(--radius-label)",
                        }}
                      >
                        {f.confidenceLabel}
                      </span>
                      <span className={`badge-severity ${f.severityClass}`}>
                        {f.severityLabel}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
        {/* Docked Evidence Detail Panel (Non-overlapping) */}
        <div className="stage-inset-overlay">
          <div
            style={{
              padding: "8px 14px",
              backgroundColor: "var(--sunken)",
              borderBottom: "1px solid var(--line)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              fontSize: "11px",
              fontFamily: "var(--font-mono)",
              color: "var(--text-2)",
            }}
          >
            <span>EVIDENCE // {active.id}</span>
            <span style={{ color: "var(--accent-text)", fontWeight: 600 }}>
              {active.confidenceConfirmed ? "CONFIRMED TEST" : "STATIC + LOGIC"}
            </span>
          </div>

          <div style={{ padding: "14px 20px", position: "relative" }}>
            <div style={{ fontSize: "11px", fontFamily: "var(--font-mono)", color: "var(--muted)", marginBottom: "4px" }}>
              {active.filePath}
            </div>
            <div style={{ position: "relative", overflow: "hidden", borderRadius: "var(--radius-control)", marginBottom: "10px" }}>
              <div
                aria-hidden="true"
                className="kairo-scan-line"
                style={{
                  position: "absolute",
                  left: 0,
                  right: 0,
                  height: "18px",
                  background: "linear-gradient(180deg, transparent, var(--accent-tint), transparent)",
                  pointerEvents: "none",
                }}
              />
              <pre
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "11px",
                  lineHeight: "1.45",
                  backgroundColor: "var(--sunken)",
                  padding: "8px 10px",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                  color: "var(--text)",
                  margin: 0,
                  overflowX: "auto",
                }}
              >
                <code>{active.snippet}</code>
              </pre>
            </div>

            <div style={{ fontSize: "11px", fontFamily: "var(--font-mono)", color: "var(--muted)", marginBottom: "4px" }}>
              {active.replayTitle}
            </div>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "8px",
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
              }}
            >
              <div
                style={{
                  flex: "1 1 160px",
                  padding: "6px 8px",
                  backgroundColor: "var(--sunken)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                }}
              >
                <div style={{ color: "var(--muted)" }}>{active.requestLabel}</div>
                <div style={{ color: "var(--text)", marginTop: "2px" }}>{active.requestValue}</div>
              </div>
              <div
                style={{
                  flex: "1 1 160px",
                  padding: "6px 8px",
                  backgroundColor: "var(--sev-critical-bg)",
                  border: "1px solid var(--sev-critical)",
                  borderRadius: "var(--radius-control)",
                }}
              >
                <div style={{ color: "var(--sev-critical)", fontWeight: 600 }}>{active.responseLabel}</div>
                <div style={{ color: "var(--text)", marginTop: "2px" }}>{active.responseValue}</div>
              </div>
            </div>
          </div>
        </div>
          </div>
        </WindowFrame>
      </div>

      <div style={{ marginTop: "12px", fontSize: "13px", color: "var(--muted)", textAlign: "right" }}>
        Click any finding above to inspect sample evidence · Synthetic test harness data
      </div>
    </div>
  );
}
