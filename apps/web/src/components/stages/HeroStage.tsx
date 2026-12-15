"use client";

import React, { useState } from "react";
import { AuditStack } from "../AuditStack";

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

  const fixes = [
    "Check the session before creating an order.",
    "Move credentials out of source and rotate the exposed key.",
    "Use a parameterized query.",
    "Restrict credentialed requests to trusted origins.",
  ];
  return (
    <figure className="hero-art">
      <AuditStack sample={selectedIdx} />
      <figcaption>
        <div className="sample-index">
          <span>Synthetic example</span>
          {SAMPLE_FINDINGS.map((item, idx) => (
            <button
              type="button"
              key={item.id}
              aria-label={item.id + " " + item.title}
              aria-pressed={selectedIdx === idx}
              onClick={() => setSelectedIdx(idx)}
            >
              {item.id}
            </button>
          ))}
        </div>
        <details className="sample-detail">
          <summary>
            <span>{active.title}</span>
            <span aria-hidden="true">+</span>
          </summary>
          <div aria-live="polite">
            <p>
              <b className={active.severityClass}>{active.severityLabel}</b> · {active.confidenceLabel}
            </p>
            <code>{active.location}</code>
            <pre tabIndex={0}>{active.snippet}</pre>
            <strong>{active.replayTitle}</strong>
            <p>
              {active.requestLabel} · {active.requestValue}
            </p>
            <p>
              {active.responseLabel} · {active.responseValue}
            </p>
            <p>
              <b>Fix</b> · {fixes[selectedIdx]}
            </p>
          </div>
        </details>
      </figcaption>
    </figure>
  );
}
