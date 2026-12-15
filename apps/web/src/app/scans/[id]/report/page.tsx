"use client";

import React, { useEffect, useState, use } from "react";
import Link from "next/link";
import { ScanSubnav } from "@/components/ScanSubnav";

interface ReportFinding {
  id: string;
  fingerprint: string;
  title: string;
  vulnerability_class: string;
  severity: string;
  confidence: string;
  status: string;
  plain_language_explanation: string;
  remediation_advice: string;
  framework?: string;
  location?: {
    file_path: string;
    start_line: number;
    end_line: number;
    snippet?: string;
  };
  route_path?: string;
  route_method?: string;
  is_ai_assisted: boolean;
  evidence: Array<{
    layer: string;
    description: string;
    request_method?: string;
    request_url?: string;
    request_body?: string;
    response_status?: number;
    response_body?: string;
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
    project_id: string;
    project_name: string;
    commit_hash: string;
    scan_date: string;
    duration_seconds: number;
    layers_executed: string[];
    layers_skipped: string[];
    model_provider?: string;
    model_name?: string;
    prompt_version?: string;
    rule_set_version: string;
    kairo_version: string;
  };
  overview: {
    total_findings: number;
    severity_counts: Record<string, number>;
    confidence_counts: Record<string, number>;
    dismissed_count: number;
  };
  findings: ReportFinding[];
  scope_and_limits: {
    routes_analyzed: number;
    files_scanned: number;
    statement: string;
  };
  routes: Array<{
    id: string;
    method: string;
    path: string;
    framework: string;
    auth_signal: string;
    ownership_signal: string;
    handler_file?: string;
    start_line?: number;
  }>;
  glossary: {
    terms: Record<string, string>;
  };
}

export default function ScanReportPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const resolvedParams = use(params);
  const scanId = resolvedParams.id;

  const [report, setReport] = useState<ReportDocument | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Share link state
  const [shareLoading, setShareLoading] = useState(false);
  const [shareUrl, setShareUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    async function fetchReport() {
      try {
        setLoading(true);
        const res = await fetch(`${apiBase}/scans/${scanId}/report`, {
          credentials: "include",
        });
        if (!res.ok) {
          throw new Error(`Failed to load audit report (HTTP ${res.status})`);
        }
        const data = await res.json();
        setReport(data);
      } catch (err: any) {
        setError(err.message || "Failed to load audit report");
      } finally {
        setLoading(false);
      }
    }
    fetchReport();
  }, [apiBase, scanId]);

  const handleCreateShareLink = async () => {
    try {
      setShareLoading(true);
      // 1. Ensure report artifact exists
      const genRes = await fetch(`${apiBase}/scans/${scanId}/reports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ format: "json" }),
      });
      if (!genRes.ok) throw new Error("Could not initialize report artifact");
      const repData = await genRes.json();

      // 2. Create share link
      const shareRes = await fetch(`${apiBase}/reports/${repData.id}/share`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ expiry_days: 14 }),
      });
      if (!shareRes.ok) throw new Error("Could not generate share link");
      const shareData = await shareRes.json();
      const fullUrl = `${window.location.origin}${shareData.share_url}`;
      setShareUrl(fullUrl);
    } catch (err: any) {
      alert(err.message || "Failed to generate share link");
    } finally {
      setShareLoading(false);
    }
  };

  const copyShareLink = () => {
    if (shareUrl) {
      navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    }
  };

  if (loading) {
    return (
      <div className="container" style={{ padding: "3rem 1.5rem" }}>
        <p style={{ color: "var(--muted)" }}>Compiling immutable security audit report...</p>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="container" style={{ padding: "3rem 1.5rem", maxWidth: "720px" }}>
        <div className="card" style={{ padding: "2rem", borderColor: "var(--sev-critical)" }}>
          <div className="eyebrow" style={{ color: "var(--sev-critical)", marginBottom: "0.35rem" }}>
            Report Status
          </div>
          <h2 style={{ color: "var(--sev-critical)", margin: "0 0 0.5rem 0", fontSize: "1.25rem" }}>Report Load Error</h2>
          <p style={{ margin: "0 0 1.25rem 0", color: "var(--muted)", fontSize: "0.9375rem" }}>
            {error || "Report could not be rendered."}
          </p>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            <Link href={`/scans/${scanId}`} className="btn btn-secondary" style={{ fontSize: "0.875rem" }}>
              ← Back to scan
            </Link>
            <Link href="/projects" className="btn btn-primary" style={{ fontSize: "0.875rem" }}>
              Go to Projects
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const { summary, overview, findings, scope_and_limits, routes, glossary } = report;

  return (
    <div className="container" style={{ padding: "3rem 1.5rem" }}>
      <ScanSubnav
        scanId={scanId}
        projectId={summary.project_id}
        status="completed"
        ruleSetVersion={summary.rule_set_version}
        createdAt={summary.scan_date}
      />

      {/* Report Header and Export Toolbar */}
      <div
        className="card"
        style={{
          padding: "1.5rem",
          marginBottom: "2rem",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "1rem",
        }}
      >
        <div>
          <span style={{ fontSize: "0.75rem", color: "var(--muted)", textTransform: "uppercase", letterSpacing: "0.05em" }}>
            Specification: {report.schema_version}
          </span>
          <h2 style={{ margin: "0.25rem 0 0 0", fontSize: "1.25rem", fontWeight: 700 }}>
            Audit Report: {summary.project_name}
          </h2>
          <p style={{ margin: "0.25rem 0 0 0", fontSize: "0.8125rem", color: "var(--muted)" }}>
            Commit <code>{summary.commit_hash.slice(0, 8)}</code> · Date {new Date(summary.scan_date).toLocaleDateString()} · Engine v{summary.kairo_version}
          </p>
        </div>

        {/* Action Buttons */}
        <div style={{ display: "flex", gap: "0.625rem", flexWrap: "wrap", alignItems: "center" }}>
          <a
            href={`${apiBase}/scans/${scanId}/export/pdf`}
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
            href={`${apiBase}/scans/${scanId}/export/sarif`}
            download
            className="btn btn-secondary"
            style={{ fontSize: "0.8125rem", textDecoration: "none" }}
          >
            Export SARIF 2.1.0
          </a>
          <a
            href={`${apiBase}/scans/${scanId}/export/json`}
            download
            className="btn btn-secondary"
            style={{ fontSize: "0.8125rem", textDecoration: "none" }}
          >
            Export JSON
          </a>
          <a
            href={`${apiBase}/scans/${scanId}/export/html`}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-secondary"
            style={{ fontSize: "0.8125rem", textDecoration: "none" }}
          >
            Printable View
          </a>
          <button
            onClick={handleCreateShareLink}
            disabled={shareLoading}
            className="btn btn-secondary"
            style={{ fontSize: "0.8125rem" }}
          >
            {shareLoading ? "Generating..." : "Share Link"}
          </button>
        </div>
      </div>

      {/* Share Link Banner if active */}
      {shareUrl && (
        <div
          className="card"
          style={{
            padding: "1rem 1.25rem",
            marginBottom: "2rem",
            backgroundColor: "var(--accent-tint)",
            borderColor: "var(--accent)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: "0.75rem",
          }}
        >
          <div>
            <strong style={{ fontSize: "0.875rem", color: "var(--accent)" }}>Unlisted Share Link Active (14-day expiry)</strong>
            <p style={{ fontSize: "0.8125rem", margin: "0.125rem 0 0 0", color: "var(--text)" }}>
              {shareUrl}
            </p>
          </div>
          <button
            onClick={copyShareLink}
            className="btn btn-secondary"
            style={{ fontSize: "0.8125rem" }}
          >
            {copied ? "Copied to Clipboard!" : "Copy URL"}
          </button>
        </div>
      )}

      {/* Result Overview Metric Blocks */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))",
          gap: "0.75rem",
          marginBottom: "2rem",
        }}
      >
        <div className="card" style={{ padding: "1rem" }}>
          <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>Total Findings</div>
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

      {/* Scope and Limitations Box (FR-R7) */}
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
          Scope and Operational Limitations
        </h3>
        <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--text-2)", lineHeight: 1.6 }}>
          {scope_and_limits.statement}
        </p>
        <p style={{ margin: "0.5rem 0 0 0", fontSize: "0.8125rem", color: "var(--muted)" }}>
          Analyzed {scope_and_limits.routes_analyzed} route endpoints across {scope_and_limits.files_scanned} files. Executed pipeline layers: {summary.layers_executed.join(", ")}.
        </p>
      </div>

      {/* Findings Section */}
      <div style={{ marginBottom: "2.5rem" }}>
        <h3 style={{ fontSize: "1.125rem", fontWeight: 700, marginBottom: "1rem" }}>
          Audited Security Findings ({findings.length})
        </h3>

        {findings.length === 0 ? (
          <div className="card" style={{ padding: "2rem", textAlign: "center" }}>
            <p style={{ color: "var(--muted)", margin: 0 }}>
              No access control or secret vulnerabilities detected within this audit scope.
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
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "1rem", flexWrap: "wrap" }}>
                    <div>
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
                        {f.is_ai_assisted && (
                          <span
                            style={{
                              fontSize: "0.6875rem",
                              fontWeight: 600,
                              padding: "0.15rem 0.45rem",
                              borderRadius: "var(--radius-control)",
                              backgroundColor: "var(--accent-tint)",
                              color: "var(--accent)",
                            }}
                          >
                            AI-Assisted
                          </span>
                        )}
                        <span style={{ fontSize: "0.75rem", color: "var(--muted)" }}>
                          Class {f.vulnerability_class}
                        </span>
                      </div>
                      <h4 style={{ margin: "0 0 0.375rem 0", fontSize: "1rem", fontWeight: 700 }}>
                        {f.title}
                      </h4>
                      {f.location && (
                        <p style={{ margin: "0 0 0.5rem 0", fontSize: "0.8125rem", color: "var(--muted)" }}>
                          Location: <code>{f.location.file_path}:{f.location.start_line}-{f.location.end_line}</code>
                          {f.route_path && <span> · Route: <code>{f.route_method} {f.route_path}</code></span>}
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Plain Language Explanation */}
                  <div style={{ marginTop: "0.75rem", fontSize: "0.875rem", color: "var(--text)" }}>
                    <strong>What is wrong:</strong>
                    <p style={{ margin: "0.25rem 0 0.75rem 0", color: "var(--text-2)", lineHeight: 1.5 }}>
                      {f.plain_language_explanation}
                    </p>
                  </div>

                  {/* Remediation Guidance */}
                  <div style={{ fontSize: "0.875rem", color: "var(--text)" }}>
                    <strong>Remediation Advice:</strong>
                    <p style={{ margin: "0.25rem 0 0.75rem 0", color: "var(--text-2)", lineHeight: 1.5 }}>
                      {f.remediation_advice}
                    </p>
                  </div>

                  {/* Dynamic Evidence snippet */}
                  {f.evidence && f.evidence.length > 0 && (
                    <div
                      style={{
                        marginTop: "0.75rem",
                        padding: "0.75rem",
                        backgroundColor: "var(--sunken)",
                        borderRadius: "var(--radius-control)",
                        fontSize: "0.8125rem",
                      }}
                    >
                      <strong style={{ color: "var(--accent)" }}>Corroborating Evidence ({f.evidence[0].layer} layer):</strong>
                      <p style={{ margin: "0.25rem 0 0.25rem 0", color: "var(--text-2)" }}>
                        {f.evidence[0].description}
                      </p>
                      {f.evidence[0].request_url && (
                        <p style={{ margin: 0, color: "var(--muted)" }}>
                          Endpoint tested: <code>{f.evidence[0].request_method} {f.evidence[0].request_url}</code>
                        </p>
                      )}
                    </div>
                  )}

                  {f.references && (
                    <p style={{ margin: "0.75rem 0 0 0", fontSize: "0.75rem", color: "var(--muted)" }}>
                      Reference: {f.references.cwe_id} ({f.references.owasp_category})
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Appendix and Glossary Section */}
      <div className="card" style={{ padding: "1.5rem" }}>
        <h3 style={{ fontSize: "1.125rem", fontWeight: 700, margin: "0 0 1rem 0" }}>
          Appendix: Security Concepts &amp; Glossary
        </h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem" }}>
          {Object.entries(glossary.terms).map(([term, def]) => (
            <div key={term} style={{ borderLeft: "2px solid var(--line)", paddingLeft: "0.75rem" }}>
              <strong style={{ fontSize: "0.8125rem", color: "var(--accent)" }}>{term}</strong>
              <p style={{ margin: "0.25rem 0 0 0", fontSize: "0.75rem", color: "var(--muted)", lineHeight: 1.4 }}>
                {def}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
