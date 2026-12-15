"use client";

import React from "react";
import Link from "next/link";
import { Contents } from "./Contents";
import { DraftBanner } from "./DraftBanner";

interface SectionItem {
  id: string;
  title: string;
}

interface LegalLayoutProps {
  title: string;
  version: string;
  effectiveDate: string;
  summary: string[];
  sections: SectionItem[];
  keyFacts?: Array<{ label: string; value: string }>;
  contactEmail?: string;
  children: React.ReactNode;
}

export function LegalLayout({
  title,
  version,
  effectiveDate,
  summary,
  sections,
  keyFacts = [
    { label: "Source Retention", value: "24h max lifecycle" },
    { label: "Tracking Cookies", value: "None used" },
    { label: "Model Training", value: "Zero customer code ingestion" },
    { label: "Compliance Target", value: "India DPDP Act 2023" },
  ],
  contactEmail = "legal@kairo.example",
  children,
}: LegalLayoutProps) {
  return (
    <div className="wrap reader">
      <DraftBanner />
      <header className="doc-title">
        <h1>{title}</h1>
        <p>
          Version {version} · Effective {effectiveDate} · Active Policy
        </p>
      </header>
      <div className="reading-grid">
        <Contents sections={sections} />
        <article className="prose legal">
          <details className="brief">
            <summary>Summary and key facts</summary>
            {summary && (
              <ul>
                {summary.map((point, i) => (
                  <li key={i}>{point}</li>
                ))}
              </ul>
            )}
            <dl>
              {keyFacts.map((fact) => (
                <div key={fact.label}>
                  <dt>{fact.label}</dt>
                  <dd>{fact.value}</dd>
                </div>
              ))}
            </dl>
          </details>
          {children}
          <section>
            <h2>Version history</h2>
            <p>
              <strong>Current Baseline</strong> - Operational baseline conforming to DPDP Act, GDPR, and
              security disclosure standards.
            </p>
            <Link href="/contact">Inquire about legal terms →</Link>
          </section>
        </article>
      </div>
    </div>
  );
}
