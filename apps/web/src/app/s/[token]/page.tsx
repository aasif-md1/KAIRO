"use client";

import React, { useEffect, useState, use } from "react";
import Link from "next/link";

interface ReportFinding {
  id: string;
  fingerprint: string;
  title: string;
  vulnerability_class: string;
  severity: string;
  confidence: string;
  plain_language_explanation: string;
  remediation_advice: string;
  location?: {
    file_path: string;
    start_line: number;
    end_line: number;
  };
  route_path?: string;
  route_method?: string;
  is_ai_assisted: boolean;
  evidence: Array<{
    layer: string;
    description: string;
  }>;
  references?: {
    cwe_id: string;
    owasp_category: string;
  };
}

interface ReportDocument {
  schema_version: string;
  summary: {
    scan_id: string;
    project_name: string;
    commit_hash: string;
    scan_date: string;
    duration_seconds: number;
    rule_set_version: string;
    kairo_version: string;
  };
  overview: {
    total_findings: number;
    severity_counts: Record<string, number>;
    confidence_counts: Record<string, number>;
  };
  findings: ReportFinding[];
  scope_and_limits: {
    statement: string;
    routes_analyzed: number;
    files_scanned: number;
  };
}

export default function SharedReportPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const resolvedParams = use(params);
  const token = resolvedParams.token;

  const [report, setReport] = useState<ReportDocument | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchSharedReport() {
      try {
        setLoading(true);
        let res = await fetch(`/api/s/${token}`);
        if (!res.ok) {
          const directRes = await fetch(`http://localhost:8000/s/${token}`).catch(() => null);
          if (directRes && directRes.ok) {
            res = directRes;
          }
        }
        if (!res.ok) {
          if (res.status === 404) {
            throw new Error("This shared security report link has expired, been revoked, or does not exist.");
          }
          throw new Error(`Failed to load shared report (HTTP ${res.status})`);
        }
        const data = await res.json();
        setReport(data);
      } catch (err: any) {
        setError(err.message || "Failed to load shared report");
      } finally {
        setLoading(false);
      }
    }
    fetchSharedReport();
  }, [token]);

  if (loading) {
    return (
      <div className="container" style={{ padding: "4rem 1.5rem", maxWidth: "900px" }}>
        <p style={{ color: "var(--muted)" }}>Validating unlisted security share token...</p>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="container" style={{ padding: "4rem 1.5rem", maxWidth: "900px" }}>
        <div className="card" style={{ padding: "2rem", borderColor: "var(--sev-critical)" }}>
          <h2 style={{ color: "var(--sev-critical)", margin: "0 0 0.5rem 0" }}>Report Unavailable</h2>
          <p style={{ margin: "0 0 1rem 0", color: "var(--text-2)" }}>{error}</p>
          <Link href="/" className="btn btn-secondary" style={{ textDecoration: "none", fontSize: "0.875rem" }}>
            Return to Homepage
          </Link>
        </div>
      </div>
    );
  }

  const { summary, overview, findings, scope_and_limits } = report;

  return (
    <div className="container" style={{ padding: "4rem 1.5rem", maxWidth: "960px" }}>
      {/* Notice Banner */}
      <div
        style={{
          padding: "0.75rem 1rem",
          marginBottom: "2rem",
          backgroundColor: "var(--sunken)",
          borderRadius: "var(--radius-control)",
          border: "1px solid var(--line)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "0.5rem",
        }}
      >
        <span style={{ fontSize: "0.8125rem", color: "var(--muted)" }}>
          Viewing shared security audit report · Request and response payloads are redacted for privacy (FR-R8).
        </span>
        <Link href="/" style={{ fontSize: "0.8125rem", color: "var(--accent)", textDecoration: "none" }}>
          Learn about KAIRO &rarr;
        </Link>
      </div>

      {/* Report Header */}
      <div className="card" style={{ padding: "1.75rem", marginBottom: "2rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h1 style={{ fontSize: "1.5rem", fontWeight: 700, margin: "0 0 0.5rem 0" }}>
              Security Audit Report: {summary.project_name}
            </h1>
            <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--muted)" }}>
              Audit completed {new Date(summary.scan_date).toLocaleDateString()} · Commit <code>{summary.commit_hash.slice(0, 8)}</code> · KAIRO v{summary.kairo_version}
            </p>
          </div>

          {/* Export Action Buttons */}
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
            <a
              href={`/api/s/${token}/export/pdf`}
              download
              className="btn btn-primary"
              style={{ fontSize: "0.8125rem", textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "6px" }}
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Download PDF
            </a>
            <a
              href={`/api/s/${token}/export/sarif`}
              download
              className="btn btn-secondary"
              style={{ fontSize: "0.8125rem", textDecoration: "none" }}
            >
              Export SARIF
            </a>
            <a
              href={`/api/s/${token}/export/json`}
              download
              className="btn btn-secondary"
              style={{ fontSize: "0.8125rem", textDecoration: "none" }}
            >
              Export JSON
            </a>
            <a
              href={`/api/s/${token}/export/html`}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-secondary"
              style={{ fontSize: "0.8125rem", textDecoration: "none" }}
            >
              Print View
            </a>
          </div>
        </div>
      </div>

      {/* Metrics Bar */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))",
          gap: "0.75rem",
          marginBottom: "2rem",
        }}
      >
        <div className="card" style={{ padding: "1rem" }}>
          <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>Total Active</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.25rem" }}>
            {overview.total_findings}
          </div>
        </div>
        <div className="card" style={{ padding: "1rem", borderColor: "var(--sev-critical)" }}>
          <div style={{ fontSize: "0.75rem", color: "var(--sev-critical)", fontWeight: 600 }}>Critical</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.25rem", color: "var(--sev-critical)" }}>
            {overview.severity_counts["Critical"] || 0}
          </div>
        </div>
        <div className="card" style={{ padding: "1rem", borderColor: "var(--sev-high)" }}>
          <div style={{ fontSize: "0.75rem", color: "var(--sev-high)", fontWeight: 600 }}>High</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.25rem", color: "var(--sev-high)" }}>
            {overview.severity_counts["High"] || 0}
          </div>
        </div>
        <div className="card" style={{ padding: "1rem", borderColor: "var(--sev-medium)" }}>
          <div style={{ fontSize: "0.75rem", color: "var(--sev-medium)", fontWeight: 600 }}>Medium</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.25rem", color: "var(--sev-medium)" }}>
            {overview.severity_counts["Medium"] || 0}
          </div>
        </div>
        <div className="card" style={{ padding: "1rem", borderColor: "var(--sev-low)" }}>
          <div style={{ fontSize: "0.75rem", color: "var(--sev-low)", fontWeight: 600 }}>Low</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.25rem", color: "var(--sev-low)" }}>
            {overview.severity_counts["Low"] || 0}
          </div>
        </div>
      </div>

      {/* Scope and Limits Statement (FR-R7) */}
      <div
        className="card"
        style={{
          padding: "1.25rem",
          marginBottom: "2rem",
          backgroundColor: "var(--sunken)",
          borderLeft: "4px solid var(--accent)",
        }}
      >
        <h3 style={{ margin: "0 0 0.5rem 0", fontSize: "0.9375rem", fontWeight: 600 }}>
          Scope and Limitations Statement
        </h3>
        <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--text-2)", lineHeight: 1.6 }}>
          {scope_and_limits.statement}
        </p>
      </div>

      {/* Findings List */}
      <div style={{ marginBottom: "2.5rem" }}>
        <h2 style={{ fontSize: "1.25rem", fontWeight: 700, marginBottom: "1rem" }}>
          Findings ({findings.length})
        </h2>

        {findings.length === 0 ? (
          <div className="card" style={{ padding: "2rem", textAlign: "center" }}>
            <p style={{ color: "var(--muted)", margin: 0 }}>
              No vulnerabilities detected within this audit scope.
            </p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
            {findings.map((f) => {
              const sevColor =
                f.severity === "Critical"
                  ? "var(--sev-critical)"
                  : f.severity === "High"
                  ? "var(--sev-high)"
                  : f.severity === "Medium"
                  ? "var(--sev-medium)"
                  : "var(--sev-low)";

              return (
                <div
                  key={f.id}
                  className="card"
                  style={{
                    padding: "1.25rem",
                    borderLeft: `4px solid ${sevColor}`,
                  }}
                >
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", marginBottom: "0.375rem" }}>
                    <span
                      style={{
                        fontSize: "0.6875rem",
                        fontWeight: 700,
                        padding: "0.15rem 0.45rem",
                        borderRadius: "var(--radius-control)",
                        backgroundColor: `${sevColor}15`,
                        color: sevColor,
                        border: `1px solid ${sevColor}40`,
                      }}
                    >
                      {f.severity.toUpperCase()}
                    </span>
                    <span
                      style={{
                        fontSize: "0.6875rem",
                        fontWeight: 600,
                        padding: "0.15rem 0.45rem",
                        borderRadius: "var(--radius-control)",
                        backgroundColor: "var(--sunken)",
                        color: "var(--muted)",
                      }}
                    >
                      {f.confidence} Confidence
                    </span>
                    <span style={{ fontSize: "0.75rem", color: "var(--muted)" }}>
                      Class {f.vulnerability_class}
                    </span>
                  </div>

                  <h3 style={{ margin: "0 0 0.5rem 0", fontSize: "1.0625rem", fontWeight: 700 }}>
                    {f.title}
                  </h3>

                  {f.location && (
                    <p style={{ margin: "0 0 0.5rem 0", fontSize: "0.8125rem", color: "var(--muted)" }}>
                      Location: <code>{f.location.file_path}:{f.location.start_line}-{f.location.end_line}</code>
                      {f.route_path && <span> · Route: <code>{f.route_method} {f.route_path}</code></span>}
                    </p>
                  )}

                  <div style={{ marginTop: "0.5rem", fontSize: "0.875rem" }}>
                    <strong>What is wrong:</strong>
                    <p style={{ margin: "0.25rem 0 0.5rem 0", color: "var(--text-2)", lineHeight: 1.5 }}>
                      {f.plain_language_explanation}
                    </p>
                  </div>

                  <div style={{ fontSize: "0.875rem" }}>
                    <strong>Remediation Advice:</strong>
                    <p style={{ margin: "0.25rem 0 0 0", color: "var(--text-2)", lineHeight: 1.5 }}>
                      {f.remediation_advice}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
