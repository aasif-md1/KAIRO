"use client";

import React, { useState } from "react";

import { ZoneArt } from "../TechnicalArt";

interface LaneInfo {
  id: string;
  tag: string;
  title: string;
  desc: string;
  outputTitle: string;
  outputSub: string;
  outputAccent?: boolean;
  telemetry: string;
}

const LANES: LaneInfo[] = [
  {
    id: "static",
    tag: "LANE 01 // DETERMINISTIC",
    title: "Tree-sitter AST & Route Table",
    desc: "Parses ASTs without executing untrusted code. Detects missing middleware on state-changing endpoints and hardcoded credentials.",
    outputTitle: "Output: Route inventory",
    outputSub: "28 endpoints mapped",
    telemetry: "ast_extract: 28 routes (Express) · 4 unauthenticated write routes flagged · 0ms runtime execution",
  },
  {
    id: "logic",
    tag: "LANE 02 // SEMANTIC",
    title: "AI-Assisted Logic Review · Disabled",
    desc: "Examines business intent and authorization rules. Identifies IDOR logic gaps where user context is unchecked.",
    outputTitle: "Output: Cited JSON logic verdict",
    outputSub: "Predicate check flagged",
    telemetry: "logic_review: redacted context fenced · routes/invoices.js:18-24 cited · verdict: missing_ownership_check",
  },
  {
    id: "dynamic",
    tag: "LANE 03 // EMPIRICAL",
    title: "Isolated Sandbox Replay",
    desc: "Spins up isolated container with strict resource and rate limits. Replays synthetic exploit request to observe true HTTP status.",
    outputTitle: "Output: Empirical HTTP trace",
    outputSub: "Replay confirmed 200 OK",
    outputAccent: true,
    telemetry: "sandbox_replay: Account B -> GET /api/invoices/inv_A -> 200 OK (marker leaked) · confidence upgraded to CONFIRMED",
  },
];

export function LayerDiagram() {
  const [activeLane, setActiveLane] = useState<string>("static");
  const current = LANES.find((l) => l.id === activeLane) || LANES[0];

  return (
    <div
      style={{
        backgroundColor: "var(--sunken)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius-card)",
        padding: "32px 24px",
        width: "100%",
        boxSizing: "border-box",
      }}
      aria-label="Three analysis layers pipeline converging into one deterministic report"
    >
      {/* Top Banner: Intake */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          flexWrap: "wrap",
          gap: "12px",
          padding: "14px 20px",
          backgroundColor: "var(--surface)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius-control)",
          maxWidth: "520px",
          margin: "0 auto",
          textAlign: "center",
        }}
      >
        <span style={{ fontFamily: "var(--font-mono)", fontSize: "13px", fontWeight: 600, color: "var(--accent-text)" }}>
          REPOSITORY INTAKE · EXAMPLE
        </span>
        <span style={{ fontSize: "14px", color: "var(--text)" }}>
          Read-only AST extraction across 28 routes
        </span>
      </div>

      {/* Animated SVG Connector Beams (Desktop) */}
      <div aria-hidden="true" style={{ maxWidth: "760px", margin: "0 auto", height: "36px" }}>
        <svg viewBox="0 0 760 36" width="100%" height="36" preserveAspectRatio="none" style={{ display: "block" }}>
          <path
            d="M380 0 V18 H126 V36"
            fill="none"
            stroke={activeLane === "static" ? "var(--accent)" : "var(--line-strong)"}
            strokeWidth={activeLane === "static" ? "2" : "1.25"}
            className={activeLane === "static" ? "kairo-beam-path" : undefined}
          />
          <path
            d="M380 0 V36"
            fill="none"
            stroke={activeLane === "logic" ? "var(--accent)" : "var(--line-strong)"}
            strokeWidth={activeLane === "logic" ? "2" : "1.25"}
            className={activeLane === "logic" ? "kairo-beam-path" : undefined}
          />
          <path
            d="M380 0 V18 H634 V36"
            fill="none"
            stroke={activeLane === "dynamic" ? "var(--accent)" : "var(--line-strong)"}
            strokeWidth={activeLane === "dynamic" ? "2" : "1.25"}
            className={activeLane === "dynamic" ? "kairo-beam-path" : undefined}
          />
        </svg>
      </div>

      {/* Three Parallel Lanes (Responsive) */}
      <div className="layer-lanes-grid">
        {LANES.map((lane) => {
          const isSelected = lane.id === activeLane;
          return (
            <button
              key={lane.id}
              type="button"
              onClick={() => setActiveLane(lane.id)}
              aria-pressed={isSelected}
              style={{
                backgroundColor: "var(--surface)",
                border: isSelected ? "1.5px solid var(--accent)" : "1px solid var(--line)",
                borderRadius: "var(--radius-control)",
                padding: "20px",
                display: "flex",
                flexDirection: "column",
                textAlign: "left",
                cursor: "pointer",
                transition: "border-color var(--dur-fast) var(--ease), transform var(--dur-fast) var(--ease)",
              }}
            >
              <ZoneArt type={lane.id === "static" ? "code" : lane.id === "logic" ? "logic" : "sandbox"} />
              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "12px",
                  color: isSelected ? "var(--accent-text)" : "var(--muted)",
                  fontWeight: isSelected ? 600 : 400,
                  marginBottom: "4px",
                }}
              >
                {lane.tag}
              </div>
              <div style={{ fontSize: "16px", fontWeight: 600, color: "var(--text)", marginBottom: "8px" }}>
                {lane.title}
              </div>
              <p style={{ fontSize: "14px", color: "var(--text-2)", lineHeight: "1.5", marginBottom: "16px" }}>
                {lane.desc}
              </p>
              <div
                style={{
                  marginTop: "auto",
                  width: "100%",
                  padding: "10px 12px",
                  backgroundColor: "var(--sunken)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-control)",
                  fontFamily: "var(--font-mono)",
                  fontSize: "12px",
                  color: "var(--text-2)",
                  boxSizing: "border-box",
                }}
              >
                <div>{lane.outputTitle}</div>
                <div style={{ color: lane.outputAccent ? "var(--status-fixed)" : "var(--muted)", marginTop: "2px" }}>
                  {lane.outputSub}
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Lane Sample Telemetry Strip */}
      <div
        style={{
          marginBottom: "20px",
          padding: "10px 14px",
          backgroundColor: "var(--surface)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius-control)",
          fontFamily: "var(--font-mono)",
          fontSize: "12px",
          color: "var(--text-2)",
          overflowX: "auto",
        }}
      >
        <span style={{ color: "var(--accent-text)", fontWeight: 600, marginRight: "8px" }}>
          [{current.id.toUpperCase()}]
        </span>
        {current.telemetry}
      </div>

      {/* Merged Synthesis Bar (Full Width) */}
      <div
        style={{
          padding: "20px 24px",
          backgroundColor: "var(--surface)",
          border: "2px solid var(--accent)",
          borderRadius: "var(--radius-control)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "16px",
        }}
      >
        <div>
          <div style={{ fontSize: "16px", fontWeight: 600, color: "var(--text)" }}>
            Deterministic Synthesis & Calibration
          </div>
          <div style={{ fontSize: "14px", color: "var(--text-2)", marginTop: "2px" }}>
            Correlates static AST facts with sandbox execution to eliminate false positives.
          </div>
        </div>

        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          <span
            style={{
              fontSize: "12px",
              fontFamily: "var(--font-mono)",
              fontWeight: 600,
              padding: "6px 12px",
              backgroundColor: "var(--accent-tint)",
              color: "var(--accent-text)",
              border: "1px solid var(--accent)",
              borderRadius: "var(--radius-label)",
            }}
          >
            CONFIRMED BY TEST
          </span>
          <span
            style={{
              fontSize: "12px",
              fontFamily: "var(--font-mono)",
              fontWeight: 600,
              padding: "6px 12px",
              backgroundColor: "var(--sunken)",
              color: "var(--text-2)",
              border: "1px solid var(--line)",
              borderRadius: "var(--radius-label)",
            }}
          >
            LIKELY
          </span>
          <span
            style={{
              fontSize: "12px",
              fontFamily: "var(--font-mono)",
              fontWeight: 600,
              padding: "6px 12px",
              backgroundColor: "var(--sunken)",
              color: "var(--muted)",
              border: "1px solid var(--line)",
              borderRadius: "var(--radius-label)",
            }}
          >
            NEEDS REVIEW
          </span>
        </div>
      </div>
    </div>
  );
}
