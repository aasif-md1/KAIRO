"use client";

import React, { useState } from "react";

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
    telemetry:
      "ast_extract: 28 routes (Express) · 4 unauthenticated write routes flagged · 0ms runtime execution",
  },
  {
    id: "logic",
    tag: "LANE 02 // SEMANTIC",
    title: "AI-Assisted Logic Review",
    desc: "Examines business intent and authorization rules. Identifies IDOR logic gaps where user context is unchecked.",
    outputTitle: "Output: Cited JSON logic verdict",
    outputSub: "Predicate check flagged",
    telemetry:
      "logic_review: redacted context fenced · routes/invoices.js:18-24 cited · verdict: missing_ownership_check",
  },
  {
    id: "dynamic",
    tag: "LANE 03 // EMPIRICAL",
    title: "Isolated Sandbox Replay",
    desc: "Spins up isolated container with strict resource and rate limits. Replays synthetic exploit request to observe true HTTP status.",
    outputTitle: "Output: Empirical HTTP trace",
    outputSub: "Replay confirmed 200 OK",
    outputAccent: true,
    telemetry:
      "sandbox_replay: Account B -> GET /api/invoices/inv_A -> 200 OK (marker leaked) · confidence upgraded to CONFIRMED",
  },
];

export function LayerDiagram() {
  const [activeLane, setActiveLane] = useState<string>("static");
  const current = LANES.find((l) => l.id === activeLane) || LANES[0];

  return (
    <div className="lanes">
      <div className="choices" role="group" aria-label="Analysis stages">
        {LANES.map((lane) => (
          <button
            key={lane.id}
            aria-pressed={lane.id === activeLane}
            onClick={() => setActiveLane(lane.id)}
          >
            {lane.id === "static"
              ? "Static analysis"
              : lane.id === "logic"
                ? "Logic review · off"
                : "Sandbox replay"}
          </button>
        ))}
      </div>
      <p aria-live="polite">
        <strong>{current.title}</strong> ·{" "}
        {current.id === "logic"
          ? "Disabled for user code. This stage is designed to inspect business intent and ownership checks."
          : current.desc}
      </p>
    </div>
  );
}
