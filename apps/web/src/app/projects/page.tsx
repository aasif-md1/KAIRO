"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";

interface Project {
  id: string;
  name: string;
  repo_full_name?: string;
  source_type: string;
  default_branch: string;
  created_at: string;
}

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    fetch(`${apiBase}/projects`, { credentials: "include" })
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setProjects(data))
      .catch(() => setProjects([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="container" style={{ padding: "2.5rem 1.5rem 4rem" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          marginBottom: "2rem",
          paddingBottom: "1.25rem",
          borderBottom: "1px solid var(--line)",
          gap: "1rem",
          flexWrap: "wrap",
        }}
      >
        <div>
          <div className="eyebrow" style={{ marginBottom: "0.35rem" }}>
            Workspace
          </div>
          <h1 style={{ fontSize: "1.75rem", marginBottom: "0.25rem" }}>Projects</h1>
          <p style={{ color: "var(--muted)", fontSize: "0.875rem" }}>
            Connected repositories and uploaded archives audited with KAIRO.
          </p>
        </div>
        <Link href="/projects/new" className="btn btn-primary">
          + Add Project
        </Link>
      </div>

      {loading ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          {[0, 1].map((idx) => (
            <div
              key={idx}
              className="card"
              style={{
                padding: "1.25rem 1.5rem",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                opacity: 0.6,
              }}
            >
              <div>
                <div style={{ width: "180px", height: "16px", backgroundColor: "var(--sunken)", borderRadius: "4px", marginBottom: "8px" }} />
                <div style={{ width: "260px", height: "12px", backgroundColor: "var(--sunken)", borderRadius: "4px" }} />
              </div>
              <div style={{ width: "96px", height: "32px", backgroundColor: "var(--sunken)", borderRadius: "6px" }} />
            </div>
          ))}
        </div>
      ) : projects.length === 0 ? (
        <div
          className="card"
          style={{
            padding: "2.75rem 2rem",
            backgroundColor: "var(--surface)",
            border: "1px solid var(--line)",
          }}
        >
          <div style={{ maxWidth: "680px", margin: "0 auto", textAlign: "center" }}>
            {/* Custom lightweight SVG repository intake illustration */}
            <div style={{ maxWidth: "360px", margin: "0 auto 1.5rem auto" }}>
              <svg
                viewBox="0 0 360 96"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                style={{ width: "100%", height: "auto", display: "block" }}
                aria-hidden="true"
              >
                <rect x="8" y="18" width="92" height="60" rx="6" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
                <text x="54" y="44" textAnchor="middle" fill="var(--text)" fontSize="11" fontWeight="600" fontFamily="var(--font-mono)">
                  REPO / ZIP
                </text>
                <text x="54" y="60" textAnchor="middle" fill="var(--muted)" fontSize="9.5" fontFamily="var(--font-sans)">
                  Read-only
                </text>

                <line x1="100" y1="48" x2="132" y2="48" stroke="var(--accent)" strokeWidth="1.5" className="kairo-beam-path" />
                <polygon points="134,48 128,44.5 128,51.5" fill="var(--accent)" />

                <rect x="134" y="14" width="92" height="68" rx="6" fill="var(--bg)" stroke="var(--accent)" strokeWidth="1.25" />
                <text x="180" y="42" textAnchor="middle" fill="var(--accent-text)" fontSize="11" fontWeight="600" fontFamily="var(--font-mono)">
                  KAIRO AUDIT
                </text>
                <text x="180" y="58" textAnchor="middle" fill="var(--muted)" fontSize="9.5" fontFamily="var(--font-sans)">
                  AST + Sandbox
                </text>

                <line x1="226" y1="48" x2="258" y2="48" stroke="var(--accent)" strokeWidth="1.5" className="kairo-beam-path" />
                <polygon points="260,48 254,44.5 254,51.5" fill="var(--accent)" />

                <rect x="260" y="18" width="92" height="60" rx="6" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
                <text x="306" y="44" textAnchor="middle" fill="var(--text)" fontSize="11" fontWeight="600" fontFamily="var(--font-mono)">
                  EVIDENCE
                </text>
                <text x="306" y="60" textAnchor="middle" fill="var(--muted)" fontSize="9.5" fontFamily="var(--font-sans)">
                  KR-V01 – V13
                </text>
              </svg>
            </div>

            <h2 style={{ fontSize: "1.375rem", marginBottom: "0.5rem" }}>No projects connected yet</h2>
            <p
              style={{
                color: "var(--muted)",
                fontSize: "0.9375rem",
                margin: "0 auto 1.5rem auto",
                maxWidth: "460px",
                lineHeight: 1.55,
              }}
            >
              Connect a GitHub repository or upload a ZIP archive of your web application to run an isolated access-control and secret audit.
            </p>
            <Link href="/projects/new" className="btn btn-primary">
              Connect a repository
            </Link>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
              gap: "1rem",
              marginTop: "2.5rem",
              paddingTop: "1.75rem",
              borderTop: "1px solid var(--line)",
            }}
          >
            <div>
              <div style={{ fontSize: "0.75rem", fontFamily: "var(--font-mono)", color: "var(--accent-text)", marginBottom: "0.25rem" }}>
                01. CONNECT SOURCE
              </div>
              <div style={{ fontSize: "0.8125rem", color: "var(--muted)", lineHeight: 1.5 }}>
                Authorize read-only GitHub repository access or upload a local ZIP archive.
              </div>
            </div>
            <div>
              <div style={{ fontSize: "0.75rem", fontFamily: "var(--font-mono)", color: "var(--accent-text)", marginBottom: "0.25rem" }}>
                02. AUTHORIZE SCAN
              </div>
              <div style={{ fontSize: "0.8125rem", color: "var(--muted)", lineHeight: 1.5 }}>
                Confirm explicit scan permission before KAIRO runs static and sandbox checks.
              </div>
            </div>
            <div>
              <div style={{ fontSize: "0.75rem", fontFamily: "var(--font-mono)", color: "var(--accent-text)", marginBottom: "0.25rem" }}>
                03. INSPECT EVIDENCE
              </div>
              <div style={{ fontSize: "0.8125rem", color: "var(--muted)", lineHeight: 1.5 }}>
                Review findings mapped to KR-V01 through KR-V13 with exact file and line citations.
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
          {projects.map((p) => (
            <div
              key={p.id}
              className="card"
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "1rem",
                flexWrap: "wrap",
                padding: "1.125rem 1.375rem",
              }}
            >
              <Link
                href={`/projects/${p.id}`}
                style={{ textDecoration: "none", color: "var(--text)", flex: "1 1 240px", minWidth: 0 }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem", flexWrap: "wrap" }}>
                  <span style={{ fontWeight: 600, fontSize: "1rem" }}>{p.name}</span>
                  <span
                    style={{
                      fontSize: "0.6875rem",
                      fontFamily: "var(--font-mono)",
                      padding: "2px 6px",
                      borderRadius: "4px",
                      backgroundColor: "var(--sunken)",
                      border: "1px solid var(--line)",
                      color: "var(--muted)",
                      textTransform: "uppercase",
                    }}
                  >
                    {p.source_type === "zip" || p.source_type === "archive" ? "ZIP" : "GitHub"}
                  </span>
                </div>
                <div style={{ fontSize: "0.75rem", color: "var(--muted)", fontFamily: "var(--font-mono)" }}>
                  {p.repo_full_name || "ZIP archive"} · {p.default_branch} · Added {new Date(p.created_at).toLocaleDateString()}
                </div>
              </Link>
              <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <Link
                  href={`/projects/${p.id}/settings`}
                  className="btn btn-secondary"
                  style={{ fontSize: "0.75rem", padding: "0.4rem 0.75rem" }}
                >
                  Settings
                </Link>
                <Link
                  href={`/projects/${p.id}`}
                  className="btn btn-secondary"
                  style={{ fontSize: "0.75rem", padding: "0.4rem 0.75rem" }}
                >
                  View Scans →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
