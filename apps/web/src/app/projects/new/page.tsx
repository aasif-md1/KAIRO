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
  const [repoSearch, setRepoSearch] = useState("");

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

  const filteredRepos = repos.filter((r) =>
    r.full_name.toLowerCase().includes(repoSearch.trim().toLowerCase())
  );

  const handleSelectRepo = (repo: GitHubRepo) => {
    setName(repo.name);
    setRepoFullName(repo.full_name);
    setDefaultBranch(repo.default_branch || "main");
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
    <div className="container" style={{ padding: "3rem 1.5rem", maxWidth: "600px" }}>
      <div style={{ marginBottom: "1.5rem" }}>
        <Link href="/projects" style={{ fontSize: "0.875rem", color: "var(--muted)", textDecoration: "none" }}>
          ← Back to projects
        </Link>
        <h1 style={{ fontSize: "1.5rem", marginTop: "0.5rem" }}>Connect Application</h1>
      </div>

      {/* Tabs */}
      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem", borderBottom: "1px solid var(--line)" }}>
        <button
          type="button"
          onClick={() => setTab("github")}
          style={{
            padding: "0.5rem 1rem",
            background: "none",
            border: "none",
            borderBottom: tab === "github" ? "2px solid var(--accent)" : "2px solid transparent",
            color: tab === "github" ? "var(--accent-text)" : "var(--muted)",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          GitHub Repository
        </button>
        <button
          type="button"
          onClick={() => setTab("zip")}
          style={{
            padding: "0.5rem 1rem",
            background: "none",
            border: "none",
            borderBottom: tab === "zip" ? "2px solid var(--accent)" : "2px solid transparent",
            color: tab === "zip" ? "var(--accent-text)" : "var(--muted)",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Upload ZIP Archive
        </button>
      </div>

      {error && (
        <div
          style={{
            padding: "0.75rem",
            backgroundColor: "var(--sev-critical-bg)",
            color: "var(--sev-critical)",
            borderRadius: "var(--radius-control)",
            fontSize: "0.875rem",
            marginBottom: "1rem",
          }}
        >
          {error}
        </div>
      )}

      {tab === "github" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
              <h2 style={{ fontSize: "1rem", margin: 0 }}>Your GitHub Repositories</h2>
              {!reposLoading && !ghConnected && (
                <a
                  href={`${apiBase}/auth/github/start`}
                  className="btn btn-secondary"
                  style={{ fontSize: "0.75rem", padding: "0.3rem 0.65rem" }}
                >
                  Connect GitHub Repos
                </a>
              )}
            </div>

            {reposLoading ? (
              <div style={{ fontSize: "0.875rem", color: "var(--muted)" }}>Loading your GitHub repositories...</div>
            ) : !ghConnected ? (
              <p style={{ fontSize: "0.8125rem", color: "var(--muted)", margin: 0 }}>
                Sign in with GitHub (or reconnect to grant repository access) to browse and select your public and private repositories automatically.
              </p>
            ) : repos.length === 0 ? (
              <p style={{ fontSize: "0.8125rem", color: "var(--muted)", margin: 0 }}>
                No repositories returned from GitHub. You can still enter <code>owner/repo</code> manually below.
              </p>
            ) : (
              <>
                <input
                  type="text"
                  className="input"
                  placeholder="Search repositories..."
                  value={repoSearch}
                  onChange={(e) => setRepoSearch(e.target.value)}
                  style={{ marginBottom: "0.75rem" }}
                />
                <div style={{ maxHeight: "240px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                  {filteredRepos.map((repo) => {
                    const selected = repoFullName === repo.full_name;
                    return (
                      <button
                        key={repo.id}
                        type="button"
                        onClick={() => handleSelectRepo(repo)}
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          padding: "0.55rem 0.75rem",
                          borderRadius: "var(--radius-control)",
                          border: selected ? "1px solid var(--accent)" : "1px solid var(--line)",
                          background: selected ? "rgba(5, 150, 105, 0.08)" : "var(--bg)",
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
                    );
                  })}
                </div>
              </>
            )}
          </div>

          <form onSubmit={handleCreateGitHub} className="card">
            <div style={{ marginBottom: "1rem" }}>
              <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.25rem" }}>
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

            <div style={{ marginBottom: "1.5rem" }}>
              <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.25rem" }}>
                GitHub Repository (owner/repo)
              </label>
              <input
                type="text"
                className="input"
                value={repoFullName}
                onChange={(e) => setRepoFullName(e.target.value)}
                placeholder="e.g. octocat/sample-vibe-app"
                required
              />
            </div>

            <button type="submit" disabled={loading} className="btn btn-primary" style={{ width: "100%" }}>
              {loading ? "Connecting..." : "Connect Repository"}
            </button>
          </form>
        </div>
      ) : (
        <form onSubmit={handleUploadZip} className="card">
          <div style={{ marginBottom: "1rem" }}>
            <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.25rem" }}>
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
            <label style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.25rem" }}>
              ZIP File (Max 50 MB)
            </label>
            <input
              type="file"
              accept=".zip"
              className="input"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              required
            />
            <p style={{ fontSize: "0.75rem", color: "var(--muted)", marginTop: "0.25rem" }}>
              Safely extracted without symlinks or binary executables.
            </p>
          </div>

          <button type="submit" disabled={loading} className="btn btn-primary" style={{ width: "100%" }}>
            {loading ? "Uploading and Extracting..." : "Upload and Create Project"}
          </button>
        </form>
      )}
    </div>
  );
}
