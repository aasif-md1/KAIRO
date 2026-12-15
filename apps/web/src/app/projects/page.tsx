"use client";

import React, { useEffect, useState } from "react";
import { Intake } from "@/components/Intake";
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
    <div className="workspace wrap">
      <header>
        <h1>Projects</h1>
        <p>Manage connected repositories, archives and their scans.</p>
      </header>
      {loading ? (
        <div className="loading-projects" role="status">
          Loading projects…
        </div>
      ) : projects.length === 0 ? (
        <section className="start">
          <Intake />
          <div>
            <h2>No projects connected yet</h2>
            <p>
              Connect a read-only GitHub repository or upload a ZIP archive. You authorize the scan
              separately before KAIRO runs any checks.
            </p>
            <Link href="/projects/new" className="btn btn-primary">
              + Add Project
            </Link>
          </div>
        </section>
      ) : (
        <div className="project-list">
          <Link href="/projects/new" className="btn btn-primary">
            + Add Project
          </Link>
          {projects.map((p) => (
            <article key={p.id}>
              <Link href={`/projects/${p.id}`}>
                <h2>
                  {p.name} <small>{p.source_type === "zip" ? "ZIP" : "GitHub"}</small>
                </h2>
                <p>
                  {p.repo_full_name || "ZIP archive"} · {p.default_branch} · Added{" "}
                  {new Date(p.created_at).toLocaleDateString()}
                </p>
              </Link>
              <Link href={`/projects/${p.id}/settings`} className="btn btn-secondary">
                Settings
              </Link>
              <Link href={`/projects/${p.id}`} className="btn btn-secondary">
                View Scans →
              </Link>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
