"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { GitBranch, FileArchive } from "lucide-react";
import { Intake } from "@/components/Intake";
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
  const [highlight, setHighlight] = useState(-1);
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
    <div className="workspace wrap connect">
      <Link href="/projects">← Back to projects</Link>
      <header><h1>Connect Application</h1><p>Choose the source for this project.</p></header>
      <div className="connection">
        <div>
          <div className="methods" role="group" aria-label="Application source type">
            <button type="button" aria-pressed={tab==="github"} onClick={() => setTab("github")}><GitBranch size={20}/>GitHub Repository</button>
            <button type="button" aria-pressed={tab==="zip"} onClick={() => setTab("zip")}><FileArchive size={20}/>Upload ZIP Archive</button>
          </div>
          {error && (
            <div role="alert"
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
                <label htmlFor="gh-name" style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.35rem" }}>
                  Project Name
                </label>
                <input id="gh-name"
                  type="text"
                  className="input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Storefront"
                  required
                />
              </div>

              <div style={{ marginBottom: "1.5rem", position: "relative" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.35rem", gap: "0.5rem", flexWrap: "wrap" }}>
                  <label htmlFor="gh-repo" style={{ fontSize: "0.875rem", fontWeight: 500 }}>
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
                <input id="gh-repo" aria-describedby="repo-help"
                  role="combobox"
                  aria-autocomplete="list"
                  aria-expanded={dropdownOpen && ghConnected && filteredRepos.length > 0}
                  aria-controls={dropdownOpen && ghConnected && filteredRepos.length > 0 ? "repo-options" : undefined}
                  aria-activedescendant={dropdownOpen && filteredRepos[highlight] ? "repo-option-"+highlight : undefined}
                  onInput={() => setHighlight(-1)}
                  onBlurCapture={() => setHighlight(-1)}
                  onKeyDown={e => {
                    if (!ghConnected || !filteredRepos.length) return;
                    if (e.key === "Escape") {
                      setDropdownOpen(false);
                      setHighlight(-1);
                    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                      e.preventDefault();
                      setDropdownOpen(true);
                      const next = e.key === "ArrowDown" ? (highlight + 1) % filteredRepos.length :
                        highlight <= 0 ? filteredRepos.length - 1 : highlight - 1;
                      setHighlight(next);
                      document.getElementById("repo-option-"+next)?.scrollIntoView({block:"nearest"});
                    } else if (e.key === "Enter" && dropdownOpen && filteredRepos[highlight]) {
                      e.preventDefault();
                      handleSelectRepo(filteredRepos[highlight]);
                      setHighlight(-1);
                    }
                  }}
                  type="text"
                  className="input"
                  value={repoFullName}
                  onFocus={() => setDropdownOpen(true)}
                  onBlur={() => setTimeout(() => setDropdownOpen(false), 180)}
                  onChange={(e) => {
                    setRepoFullName(e.target.value);
                    setDropdownOpen(true);
                  }}
                  placeholder={ghConnected ? "Select or type owner/repo..." : "e.g. octocat/sample-app"}
                  required
                  autoComplete="off"
                />
                <p className="hint" id="repo-help">Use the owner and repository name separated by a slash, e.g. octocat/sample-app.</p>
                {dropdownOpen && ghConnected && filteredRepos.length > 0 && (
                  <div id="repo-options" role="listbox" aria-label="Matching repositories"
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
                    {filteredRepos.map((repo, index) => (
                      <button
                        key={repo.id} role="option" id={"repo-option-"+index} aria-selected={index===highlight} tabIndex={-1}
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
                <label htmlFor="zip-name" style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.35rem" }}>
                  Project Name
                </label>
                <input id="zip-name"
                  type="text"
                  className="input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Storefront"
                  required
                />
              </div>

              <div style={{ marginBottom: "1.5rem" }}>
                <label htmlFor="zip-file" style={{ display: "block", fontSize: "0.875rem", fontWeight: 500, marginBottom: "0.35rem" }}>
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
                  <input id="zip-file"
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
        <aside>
          <Intake />
          <h2>After connection</h2>
          <p>{tab==="github" ? "GitHub access is read-only. KAIRO never commits code, opens pull requests or modifies branches." : "The ZIP becomes the project source. Connecting it does not start a scan."}</p>
          <p>Authorize each scan from the project. KAIRO tests an isolated copy and lets you review the evidence.</p>
          <p>Per-project AES-256 keys protect source snapshots until deletion at scan completion, within 24 hours at most.</p>
        </aside>
      </div>
    </div>
  );
}
