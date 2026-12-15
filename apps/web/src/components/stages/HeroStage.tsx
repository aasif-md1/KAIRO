"use client";

import React, { useState } from "react";
import { AuditIllustration } from "./AuditIllustration";
import styles from "./HeroStage.module.css";

interface SampleFinding {
  id: string;
  title: string;
  location: string;
  confidenceLabel: string;
  severityLabel: string;
  severityClass: string;
  filePath: string;
  snippet: string;
  evidenceLine: number;
  replayTitle: string;
  requestLabel: string;
  requestValue: string;
  responseLabel: string;
  responseValue: string;
}

const SAMPLE_FINDINGS: SampleFinding[] = [
  {
    id: "KR-V01",
    title: "Order creation without authentication",
    location: "POST /api/orders routes/orders.js:42",
    confidenceLabel: "Confirmed by test",
    severityLabel: "▲ HIGH",
    severityClass: "badge-high",
    filePath: "routes/orders.js:42",
    evidenceLine: 1,
    snippet: `router.post('/orders', async (req, res) => {
  // Missing requireAuth middleware
  const order = await db.orders.create(req.body);
  return res.json(order);
});`,
    replayTitle: "Sandbox replay",
    requestLabel: "REQUEST (No Auth)",
    requestValue: "POST /api/orders",
    responseLabel: "RESPONSE 200 OK",
    responseValue: '{"order_id": 9812}',
  },
  {
    id: "KR-V05",
    title: "Hardcoded Stripe secret key",
    location: "config/payment.js:14",
    confidenceLabel: "Confirmed",
    severityLabel: "◆ CRITICAL",
    severityClass: "badge-critical",
    filePath: "config/payment.js:14",
    evidenceLine: 2,
    snippet: `export const stripeConfig = {
  // Secret literal committed to source
  secretKey: "<REDACTED_SECRET_KEY>",
  webhookTolerance: 300,
};`,
    replayTitle: "Static rule match",
    requestLabel: "AST RULE",
    requestValue: "high_entropy_literal",
    responseLabel: "EXPOSURE RISK",
    responseValue: "Secret in repo",
  },
  {
    id: "KR-V08",
    title: "SQL injection in product search",
    location: "GET /api/products/search services/db.js:88",
    confidenceLabel: "Likely",
    severityLabel: "◆ CRITICAL",
    severityClass: "badge-critical",
    filePath: "services/db.js:88",
    evidenceLine: 1,
    snippet: `const q = req.query.q;
const sql = \`SELECT * FROM products WHERE name LIKE '%\${q}%'\`;
return db.query(sql); // Unparameterized`,
    replayTitle: "Sandbox error check",
    requestLabel: "PROBE (q=' OR 1=1)",
    requestValue: "GET /api/products/search",
    responseLabel: "SQL ERROR 500",
    responseValue: "syntax error near '''",
  },
  {
    id: "KR-V10",
    title: "Wildcard CORS with credentials",
    location: "ALL /api/* server.js:29",
    confidenceLabel: "Confirmed",
    severityLabel: "● MEDIUM",
    severityClass: "badge-medium",
    filePath: "server.js:29",
    evidenceLine: 1,
    snippet: `app.use(cors({
  origin: true,        // Reflects arbitrary Origin
  credentials: true,   // Allows session cookies
}));`,
    replayTitle: "CORS origin check",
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
    <section className={styles.report} aria-label="Sample audit report">
      <div className={styles.overview}>
        <div>
          <p className={styles.kicker}>Sample audit</p>
          <h2>acme-storefront-api</h2>
          <p className={styles.meta}>main · 28 routes scanned in 42s</p>
          <dl className={styles.counts}>
            <div><dt>Critical</dt><dd style={{ color: "var(--sev-critical)" }}>2</dd></div>
            <div><dt>High</dt><dd style={{ color: "var(--sev-high)" }}>1</dd></div>
            <div><dt>Medium</dt><dd style={{ color: "var(--sev-medium)" }}>1</dd></div>
          </dl>
        </div>
        <AuditIllustration />
      </div>

      <div className={styles.details}>
        <div className={styles.findings} role="group" aria-label="Select a sample finding">
          {SAMPLE_FINDINGS.map((f, idx) => (
            <button
              key={f.id}
              type="button"
              aria-pressed={idx === selectedIdx}
              data-finding={f.id}
              onClick={() => setSelectedIdx(idx)}
            >
              <span className={styles.row}>
                {f.id}
                <span className={`badge-severity ${f.severityClass}`}>{f.severityLabel}</span>
              </span>
              <strong>{f.title}</strong>
              <span className={styles.location}>{f.location}</span>
            </button>
          ))}
        </div>

        <div className={styles.evidence} aria-live="polite" aria-atomic="true">
          <div className={styles.row}>
            <strong>Evidence · {active.id}</strong>
            <span>{active.confidenceLabel}</span>
          </div>
          <div className={styles.source}>
            <div>{active.filePath}</div>
            <pre tabIndex={0} aria-label="Code excerpt">
              <code>{active.snippet.split("\n").map((line, i) => (
                <span key={i} data-evidence={i === active.evidenceLine}>{line}{"\n"}</span>
              ))}</code>
            </pre>
          </div>
          <div>
            <strong>{active.replayTitle}</strong>
            <dl className={styles.replay}>
              <div><dt>{active.requestLabel}</dt><dd>{active.requestValue}</dd></div>
              <div><dt>{active.responseLabel}</dt><dd>{active.responseValue}</dd></div>
            </dl>
          </div>
        </div>
      </div>
      <footer className={styles.note}>
        <span>Select a finding to inspect the evidence.</span>
        <span>SARIF / PDF</span>
      </footer>
    </section>
  );
}
