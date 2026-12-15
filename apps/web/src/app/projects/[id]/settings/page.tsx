"use client";

import React, { use, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

const SAMPLE_TEST_ACCOUNTS = [
  {
    id: "user_a",
    role: "user",
    login_type: "json",
    login_path: "/api/auth/login",
    fields: { email: "user_a@example.com", password: "Password123!" },
  },
  {
    id: "user_b",
    role: "user",
    login_type: "json",
    login_path: "/api/auth/login",
    fields: { email: "user_b@example.com", password: "Password123!" },
  },
];

export default function ProjectSettingsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: projectId } = use(params);
  const router = useRouter();
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [defaultBranch, setDefaultBranch] = useState("main");
  const [startCommand, setStartCommand] = useState("");
  const [testPort, setTestPort] = useState(3000);
  const [envVarsText, setEnvVarsText] = useState("{}");
  const [testAccountsText, setTestAccountsText] = useState("[]");
  const [aiReviewEnabled, setAiReviewEnabled] = useState(false);

  useEffect(() => {
    fetch(`${apiBase}/projects/${projectId}`, { credentials: "include" })
      .then((r) => {
        if (!r.ok) throw new Error("Failed to load project settings.");
        return r.json();
      })
      .then((data) => {
        setName(data.name || "");
        setDefaultBranch(data.default_branch || "main");
        const cfg = data.config || {};
        setStartCommand(cfg.start_command || "");
        setTestPort(cfg.test_port || 3000);
        setEnvVarsText(JSON.stringify(cfg.env_vars || {}, null, 2));
        setTestAccountsText(JSON.stringify(cfg.test_accounts || [], null, 2));
        setAiReviewEnabled(Boolean(cfg.ai_review_enabled));
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [apiBase, projectId]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    let parsedEnv: Record<string, string> = {};
    let parsedAccounts: unknown[] = [];

    try {
      parsedEnv = JSON.parse(envVarsText || "{}");
      if (typeof parsedEnv !== "object" || Array.isArray(parsedEnv) || parsedEnv === null) {
        throw new Error("Environment variables must be a JSON object.");
      }
    } catch (err: any) {
      setError(`Invalid Environment Variables JSON: ${err.message}`);
      return;
    }

    try {
      parsedAccounts = JSON.parse(testAccountsText || "[]");
      if (!Array.isArray(parsedAccounts)) {
        throw new Error("Test accounts must be a JSON array.");
      }
    } catch (err: any) {
      setError(`Invalid Test Accounts JSON: ${err.message}`);
      return;
    }

    setSaving(true);
    try {
      const metaRes = await fetch(`${apiBase}/projects/${projectId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          name: name.trim(),
          default_branch: defaultBranch.trim() || "main",
        }),
      });
      if (!metaRes.ok) {
        const d = await metaRes.json().catch(() => ({}));
        throw new Error(d.detail || "Failed to update project metadata.");
      }

      const cfgRes = await fetch(`${apiBase}/projects/${projectId}/config`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          start_command: startCommand.trim() || null,
          test_port: Number(testPort) || 3000,
          env_vars: parsedEnv,
          test_accounts: parsedAccounts,
          ai_review_enabled: aiReviewEnabled,
        }),
      });
      if (!cfgRes.ok) {
        const d = await cfgRes.json().catch(() => ({}));
        throw new Error(d.detail || "Failed to save dynamic testing configuration.");
      }

      setSuccess("Project settings saved.");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteProject = async () => {
    setDeleting(true);
    setError(null);
    try {
      const res = await fetch(`${apiBase}/projects/${projectId}`, {
        method: "DELETE",
        credentials: "include",
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        throw new Error(d.detail || "Failed to delete project.");
      }
      router.push("/projects");
    } catch (err: any) {
      setError(err.message);
      setDeleting(false);
    }
  };

  if (loading) {
    return <div className="container" style={{ padding: "4rem 1.5rem" }}>Loading settings...</div>;
  }

  return (
    <div className="container" style={{ padding: "2.5rem 1.5rem 4rem", maxWidth: "860px" }}>
      <div
        style={{
          marginBottom: "1.75rem",
          paddingBottom: "1.25rem",
          borderBottom: "1px solid var(--line)",
        }}
      >
        <Link href={`/projects/${projectId}`} style={{ fontSize: "0.8125rem", color: "var(--muted)", textDecoration: "none", display: "inline-block", marginBottom: "0.5rem" }}>
          ← Back to project
        </Link>
        <div className="eyebrow" style={{ marginBottom: "0.3rem" }}>
          Project Configuration
        </div>
        <h1 style={{ fontSize: "1.75rem", marginBottom: "0.25rem" }}>Project Settings</h1>
        <p style={{ color: "var(--muted)", fontSize: "0.875rem" }}>
          Configure isolated dynamic sandbox execution, synthetic test accounts, and project lifecycle.
        </p>
      </div>

      {error && (
        <div
          style={{
            padding: "0.75rem 1rem",
            backgroundColor: "var(--sev-critical-bg)",
            color: "var(--sev-critical)",
            borderRadius: "var(--radius-control)",
            fontSize: "0.875rem",
            marginBottom: "1.25rem",
          }}
        >
          {error}
        </div>
      )}

      {success && (
        <div
          style={{
            padding: "0.75rem 1rem",
            backgroundColor: "rgba(5, 150, 105, 0.12)",
            color: "var(--accent)",
            border: "1px solid var(--accent)",
            borderRadius: "var(--radius-control)",
            fontSize: "0.875rem",
            marginBottom: "1.25rem",
          }}
        >
          {success}
        </div>
      )}

      <form onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <h2 style={{ fontSize: "1.1rem", margin: 0 }}>General</h2>
          <div>
            <label htmlFor="config-1" style={{ display: "block", fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Project Name
            </label>
            <input id="config-1"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              style={{
                width: "100%",
                padding: "0.55rem 0.75rem",
                borderRadius: "var(--radius-control)",
                border: "1px solid var(--line-strong)",
                background: "var(--bg)",
                color: "var(--text)",
              }}
            />
          </div>
          <div>
            <label htmlFor="config-2" style={{ display: "block", fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Default Branch
            </label>
            <input id="config-2"
              type="text"
              value={defaultBranch}
              onChange={(e) => setDefaultBranch(e.target.value)}
              style={{
                width: "100%",
                padding: "0.55rem 0.75rem",
                borderRadius: "var(--radius-control)",
                border: "1px solid var(--line-strong)",
                background: "var(--bg)",
                color: "var(--text)",
              }}
            />
          </div>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Dynamic Sandbox Testing</h2>
          <p style={{ fontSize: "0.8125rem", color: "var(--muted)", margin: 0 }}>
            KAIRO boots your app in an isolated container (when Docker is available) and probes routes using synthetic accounts.
          </p>

          <div className="kairo-grid-2-1">
            <div>
              <label htmlFor="config-3" style={{ display: "block", fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.35rem" }}>
                Start Command
              </label>
              <input id="config-3"
                type="text"
                placeholder="e.g. npm start or uvicorn app:app --host 0.0.0.0 --port 3000"
                value={startCommand}
                onChange={(e) => setStartCommand(e.target.value)}
                style={{
                  width: "100%",
                  padding: "0.55rem 0.75rem",
                  borderRadius: "var(--radius-control)",
                  border: "1px solid var(--line-strong)",
                  background: "var(--bg)",
                  color: "var(--text)",
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.8125rem",
                }}
              />
            </div>
            <div>
              <label htmlFor="config-4" style={{ display: "block", fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.35rem" }}>
                App Port
              </label>
              <input id="config-4"
                type="number"
                value={testPort}
                onChange={(e) => setTestPort(Number(e.target.value))}
                min={1}
                max={65535}
                style={{
                  width: "100%",
                  padding: "0.55rem 0.75rem",
                  borderRadius: "var(--radius-control)",
                  border: "1px solid var(--line-strong)",
                  background: "var(--bg)",
                  color: "var(--text)",
                }}
              />
            </div>
          </div>

          <div>
            <label htmlFor="config-5" style={{ display: "block", fontSize: "0.8125rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Sandbox Environment Variables (JSON)
            </label>
            <textarea id="config-5"
              rows={4}
              value={envVarsText}
              onChange={(e) => setEnvVarsText(e.target.value)}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "var(--radius-control)",
                border: "1px solid var(--line-strong)",
                background: "var(--bg)",
                color: "var(--text)",
                fontFamily: "var(--font-mono)",
                fontSize: "0.8125rem",
              }}
            />
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.35rem", gap: "0.5rem", flexWrap: "wrap" }}>
              <label htmlFor="config-6" style={{ fontSize: "0.8125rem", fontWeight: 600 }}>
                Synthetic Test Accounts (JSON Array)
              </label>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ fontSize: "0.75rem", padding: "0.25rem 0.6rem" }}
                onClick={() => setTestAccountsText(JSON.stringify(SAMPLE_TEST_ACCOUNTS, null, 2))}
              >
                Insert Sample User A / User B
              </button>
            </div>
            <textarea id="config-6"
              rows={8}
              value={testAccountsText}
              onChange={(e) => setTestAccountsText(e.target.value)}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "var(--radius-control)",
                border: "1px solid var(--line-strong)",
                background: "var(--bg)",
                color: "var(--text)",
                fontFamily: "var(--font-mono)",
                fontSize: "0.8125rem",
              }}
            />
          </div>

          <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.875rem", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={aiReviewEnabled}
              onChange={(e) => setAiReviewEnabled(e.target.checked)}
            />
            Enable AI-assisted logic review for this project
          </label>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end" }}>
          <button type="submit" disabled={saving} className="btn btn-primary">
            {saving ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </form>

      <div
        className="card"
        style={{
          marginTop: "2.5rem",
          borderColor: "var(--sev-critical)",
          display: "flex",
          flexDirection: "column",
          gap: "0.75rem",
        }}
      >
        <h2 style={{ fontSize: "1.1rem", color: "var(--sev-critical)", margin: 0 }}>Danger Zone</h2>
        <p style={{ fontSize: "0.875rem", color: "var(--muted)", margin: 0 }}>
          Permanently remove this project, all scan history, findings, reports, and uploaded source archives. This action cannot be undone.
        </p>

        {!confirmDelete ? (
          <div>
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="btn btn-secondary"
              style={{ color: "var(--sev-critical)", borderColor: "var(--sev-critical)" }}
            >
              Delete Project
            </button>
          </div>
        ) : (
          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <button
              type="button"
              onClick={handleDeleteProject}
              disabled={deleting}
              className="btn"
              style={{
                backgroundColor: "var(--sev-critical)",
                color: "#ffffff",
                border: "none",
              }}
            >
              {deleting ? "Deleting..." : `Confirm Delete "${name}"`}
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              disabled={deleting}
              className="btn btn-secondary"
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
