"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

interface GitHubRepo {
  id: number;
  name: string;
  full_name: string;
  private: boolean;
  default_branch: string;
}

export default function NewProjectPage() {
  const router = useRouter();
  const [tab, setTab] = useState<"github" | "zip">("github");
  const [name, setName] = useState("");
  const [repoFullName, setRepoFullName] = useState("");
  const [defaultBranch, setDefaultBranch] = useState("main");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [reposLoading, setReposLoading] = useState(true);
  const [ghConnected, setGhConnected] = useState(false);
  const [repos, setRepos] = useState<GitHubRepo[]>([]);
  const [dropdownOpen, setDropdownOpen] = useState(false);

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    fetch(`${apiBase}/installations/github/repos`, { credentials: "include" })
      .then((r) => (r.ok ? r.json() : { connected: false, repos: [] }))
      .then((data) => {
        setGhConnected(Boolean(data.connected));
        setRepos(Array.isArray(data.repos) ? data.repos : []);
      })
      .catch(() => {
        setGhConnected(false);
        setRepos([]);
      })
      .finally(() => setReposLoading(false));
  }, [apiBase]);

  const filteredRepos = repos.filter((r) => {
    const q = repoFullName.trim().toLowerCase();
    return !q || r.full_name.toLowerCase().includes(q);
  });

  const handleSelectRepo = (repo: GitHubRepo) => {
    if (!name.trim()) {
      setName(repo.name);
    }
    setRepoFullName(repo.full_name);
    setDefaultBranch(repo.default_branch || "main");
    setDropdownOpen(false);
  };

  const handleCreateGitHub = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !repoFullName) return;
    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${apiBase}/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          name,
          repo_full_name: repoFullName,
          source_type: "github",
          default_branch: defaultBranch || "main",
        }),
      });

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Failed to connect project.");
      }

      const proj = await res.json();
      router.push(`/projects/${proj.id}`);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleUploadZip = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !file) return;
    setLoading(true);
    setError(null);

    try {
      // 1. Create project
      const res = await fetch(`${apiBase}/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          name,
          source_type: "archive",
          default_branch: "main",
        }),
      });

      if (!res.ok) throw new Error("Failed to create project container.");
      const proj = await res.json();

      // 2. Upload ZIP
      const formData = new FormData();
      formData.append("file", file);

      const upRes = await fetch(`${apiBase}/projects/${proj.id}/archive`, {
        method: "POST",
        credentials: "include",
        body: formData,
      });

      if (!upRes.ok) {
        const upData = await upRes.json();
        throw new Error(upData.detail || "Failed to extract ZIP archive.");
      }

      router.push(`/projects/${proj.id}`);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ padding: "2.5rem 1.5rem 4rem" }}>
      <div
        style={{
          marginBottom: "2rem",
          paddingBottom: "1.25rem",
          borderBottom: "1px solid var(--line)",
        }}
      >
        <Link
          href="/projects"
          style={{ fontSize: "0.8125rem", color: "var(--muted)", textDecoration: "none", display: "inline-block", marginBottom: "0.5rem" }}
        >
          ← Back to projects
        </Link>
        <h1 style={{ fontSize: "1.75rem", marginBottom: "0.25rem" }}>Connect Application</h1>
        <p style={{ color: "var(--muted)", fontSize: "0.875rem" }}>
          Choose a read-only GitHub repository or upload a local ZIP archive to configure your audit target.
        </p>
      </div>

      <div className="grid-12" style={{ alignItems: "start" }}>
        {/* Left Column: Intake Tabs & Forms */}
        <div className="col-7">
          {/* Segmented Source Selector */}
          <div
            role="tablist"
            aria-label="Application source type"
            style={{
              display: "inline-flex",
              gap: "0.25rem",
              padding: "0.25rem",
              backgroundColor: "var(--sunken)",
              border: "1px solid var(--line)",
              borderRadius: "var(--radius-control)",
              marginBottom: "1.25rem",
            }}
          >
            <button
              type="button"
              role="tab"
              aria-selected={tab === "github"}
              onClick={() => setTab("github")}
              style={{
                padding: "0.5rem 1rem",
                backgroundColor: tab === "github" ? "var(--surface)" : "transparent",
                border: tab === "github" ? "1px solid var(--line)" : "1px solid transparent",
                borderRadius: "calc(var(--radius-control) - 2px)",
                color: tab === "github" ? "var(--text)" : "var(--muted)",
                fontWeight: 600,
                fontSize: "0.875rem",
                cursor: "pointer",
              }}
            >
              GitHub Repository
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "zip"}
              onClick={() => setTab("zip")}
              style={{
                padding: "0.5rem 1rem",
                backgroundColor: tab === "zip" ? "var(--surface)" : "transparent",
                border: tab === "zip" ? "1px solid var(--line)" : "1px solid transparent",
                borderRadius: "calc(var(--radius-control) - 2px)",
                color: tab === "zip" ? "var(--text)" : "var(--muted)",
                fontWeight: 600,
                fontSize: "0.875rem",
                cursor: "pointer",
              }}
            >
              Upload ZIP Archive
            </button>
          </div>

          {error && (
            <div
              style={{
                padding: "0.75rem 1rem",
                backgroundColor: "var(--sev-critical-bg)",
                color: "var(--sev-critical)",
                border: "1px solid var(--sev-critical)",
                borderRadius: "var(--radius-control)",
                fontSize: "0.875rem",
                marginBottom: "1rem",
              }}
            >
              {error}
            </div>
          )}

          {tab === "github" ? (
            <form onSubmit={handleCreateGitHub} className="card" style={{ padding: "1.5rem" }}>
              <div style={{ marginBottom: "1.125rem" }}>
                <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.35rem" }}>
                  Project Name
                </label>
                <input
                  type="text"
                  className="input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. my-vibe-app"
                  required
                />
              </div>

              <div style={{ marginBottom: "1.5rem", position: "relative" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.35rem", gap: "0.5rem", flexWrap: "wrap" }}>
                  <label style={{ fontSize: "0.875rem", fontWeight: 500 }}>
                    GitHub Repository (owner/repo)
                  </label>
                  {!reposLoading && !ghConnected && (
                    <a
                      href={`${apiBase}/auth/github/start`}
                      style={{ fontSize: "0.75rem", color: "var(--accent-text)", textDecoration: "none", fontWeight: 500 }}
                    >
                      Load my GitHub repos →
                    </a>
                  )}
                </div>
                <input
                  type="text"
                  className="input"
                  value={repoFullName}
                  onFocus={() => setDropdownOpen(true)}
                  onBlur={() => setTimeout(() => setDropdownOpen(false), 180)}
                  onChange={(e) => {
                    setRepoFullName(e.target.value);
                    setDropdownOpen(true);
                  }}
                  placeholder={ghConnected ? "Select or type owner/repo..." : "e.g. octocat/sample-vibe-app"}
                  required
                  autoComplete="off"
                />
                {dropdownOpen && ghConnected && filteredRepos.length > 0 && (
                  <div
                    style={{
                      position: "absolute",
                      top: "100%",
                      left: 0,
                      right: 0,
                      zIndex: 20,
                      marginTop: "0.25rem",
                      maxHeight: "220px",
                      overflowY: "auto",
                      backgroundColor: "var(--surface)",
                      border: "1px solid var(--line-strong)",
                      borderRadius: "var(--radius-control)",
                      boxShadow: "0 10px 25px rgba(0,0,0,0.25)",
                    }}
                  >
                    {filteredRepos.map((repo) => (
                      <button
                        key={repo.id}
                        type="button"
                        onMouseDown={(e) => {
                          e.preventDefault();
                          handleSelectRepo(repo);
                        }}
                        style={{
                          width: "100%",
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          padding: "0.55rem 0.75rem",
                          background: "transparent",
                          border: "none",
                          borderBottom: "1px solid var(--line)",
                          color: "var(--text)",
                          cursor: "pointer",
                          textAlign: "left",
                        }}
                      >
                        <span style={{ fontSize: "0.875rem", fontWeight: 500 }}>{repo.full_name}</span>
                        <span style={{ fontSize: "0.75rem", color: "var(--muted)" }}>
                          {repo.private ? "Private" : "Public"} · {repo.default_branch}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <button type="submit" disabled={loading} className="btn btn-primary" style={{ width: "100%" }}>
                {loading ? "Connecting..." : "Connect Repository"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleUploadZip} className="card" style={{ padding: "1.5rem" }}>
              <div style={{ marginBottom: "1.125rem" }}>
                <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.35rem" }}>
                  Project Name
                </label>
                <input
                  type="text"
                  className="input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. offline-vibe-app"
                  required
                />
              </div>

              <div style={{ marginBottom: "1.5rem" }}>
                <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.35rem" }}>
                  ZIP Archive (Max 50 MB)
                </label>
                <div
                  style={{
                    padding: "1rem",
                    backgroundColor: "var(--sunken)",
                    border: "1px dashed var(--line-strong)",
                    borderRadius: "var(--radius-control)",
                  }}
                >
                  <input
                    type="file"
                    accept=".zip"
                    className="input"
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                    required
                  />
                  {file ? (
                    <div style={{ fontSize: "0.75rem", fontFamily: "var(--font-mono)", color: "var(--accent-text)", marginTop: "0.5rem" }}>
                      Selected: {file.name} ({(file.size / 1024).toFixed(1)} KB)
                    </div>
                  ) : (
                    <p style={{ fontSize: "0.75rem", color: "var(--muted)", marginTop: "0.5rem" }}>
                      Safely extracted without symlinks or binary executables.
                    </p>
                  )}
                </div>
              </div>

              <button type="submit" disabled={loading} className="btn btn-primary" style={{ width: "100%" }}>
                {loading ? "Uploading and Extracting..." : "Upload and Create Project"}
              </button>
            </form>
          )}
        </div>

        {/* Right Column: Onboarding Context & Security Guarantees */}
        <div className="col-5">
          <div className="card" style={{ padding: "1.5rem", backgroundColor: "var(--surface)" }}>
            <div className="eyebrow" style={{ marginBottom: "0.5rem" }}>
              What Happens Next
            </div>
            <h2 style={{ fontSize: "1.0625rem", marginBottom: "1rem" }}>
              Read-only intake and isolated execution
            </h2>
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div style={{ paddingBottom: "0.875rem", borderBottom: "1px solid var(--line)" }}>
                <div style={{ fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.2rem" }}>
                  1. Zero write permissions
                </div>
                <p style={{ fontSize: "0.8125rem", color: "var(--muted)", lineHeight: 1.5 }}>
                  KAIRO requests read-only repository access. It never commits code, opens pull requests, or modifies your branches.
                </p>
              </div>
              <div style={{ paddingBottom: "0.875rem", borderBottom: "1px solid var(--line)" }}>
                <div style={{ fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.2rem" }}>
                  2. Explicit scan authorization
                </div>
                <p style={{ fontSize: "0.8125rem", color: "var(--muted)", lineHeight: 1.5 }}>
                  Adding a project only registers the source target. You authorize each scan explicitly from the project workspace.
                </p>
              </div>
              <div>
                <div style={{ fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.2rem" }}>
                  3. Ephemeral retention (&le; 24 hours)
                </div>
                <p style={{ fontSize: "0.8125rem", color: "var(--muted)", lineHeight: 1.5 }}>
                  Source code is encrypted with per-project AES-256 keys during analysis and purged when the scan completes.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
