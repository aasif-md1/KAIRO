"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Contents } from "@/components/Contents";
import { DraftBanner } from "@/components/DraftBanner";
import { DiagramArchitecture } from "@/components/diagrams/DiagramArchitecture";
import { DiagramDataLifecycle } from "@/components/diagrams/DiagramDataLifecycle";
import { Check, Copy } from "lucide-react";

export default function SecurityPage() {
  const contactEmail = process.env.NEXT_PUBLIC_SECURITY_EMAIL || "security@kairo.example";
  const [copied, setCopied] = useState(false);

  const handleCopyEmail = () => {
    navigator.clipboard
      ?.writeText(contactEmail)
      .then(() => {
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      })
      .catch(() => setCopied(false));
  };

  return (
    <div style={{ position: "relative" }}>
      <DraftBanner />

      <div className="wrap reader">
        <header className="doc-title">
          <h1>Security architecture</h1>
          <p>Three trust boundaries separate your browser, project metadata and untrusted code.</p>
        </header>
        <DiagramArchitecture />
      </div>
      <section className="ink lifecycle">
        <div className="wrap">
          <h2>Source code lifecycle</h2>
          <DiagramDataLifecycle />
          <p>
            The 24-hour limit applies to source snapshots, including cancelled scans.{" "}
            <Link href="/privacy#retention">Account and report retention →</Link>
          </p>
        </div>
      </section>
      <div className="wrap reader reading-grid">
        <Contents
          sections={[
            { id: "isolation", title: "Isolation" },
            { id: "encryption", title: "Encryption" },
            { id: "model-use", title: "Model use" },
            { id: "disclosure", title: "Disclosure" },
            { id: "security-txt", title: "Security contact" },
          ]}
        />
        <article className="prose">
          <p>
            KAIRO requests only read-only archive downloads and never commits to repositories. Dynamic
            tests run on dedicated runner nodes. Customer code is never used to train machine learning
            models.
          </p>
          <div id="isolation">
            <span className="eyebrow">Section 01</span>
            <h2 className="section-h2" style={{ fontSize: "28px", marginBottom: "16px" }}>
              Sandbox isolation via gVisor kernel
            </h2>
            <p className="body-p" style={{ marginBottom: "16px" }}>
              Dynamic execution of customer code introduces inherent security risks. KAIRO relies on
              Google gVisor, an application kernel that intercepts system calls in user space rather than
              passing them directly to the host Linux kernel.
            </p>
            <p className="body-p">
              Network isolation is strictly enforced: the container has loopback access only. No external
              Internet egress is permitted, preventing data exfiltration and external scanning attacks.
            </p>
          </div>

          {/* Section 2: Cryptography */}
          <div id="encryption" style={{ borderTop: "1px solid var(--line)", paddingTop: "48px" }}>
            <span className="eyebrow">Section 02</span>
            <h2 className="section-h2" style={{ fontSize: "28px", marginBottom: "16px" }}>
              Cryptography and key derivation
            </h2>
            <p className="body-p" style={{ marginBottom: "16px" }}>
              Sensitive values (such as test environment variables and GitHub OAuth tokens) are encrypted
              at rest using AES-256-GCM.
            </p>
            <p className="body-p">
              Each project uses distinct encryption keys derived via HKDF-SHA256, ensuring multi-tenant
              cryptographic isolation.
            </p>
          </div>

          {/* Section 3: Model Policy */}
          <div id="model-use" style={{ borderTop: "1px solid var(--line)", paddingTop: "48px" }}>
            <span className="eyebrow">Section 03</span>
            <h2 className="section-h2" style={{ fontSize: "28px", marginBottom: "16px" }}>
              Policy on machine learning models
            </h2>
            <p className="body-p" style={{ marginBottom: "16px" }}>
              KAIRO does not use customer source code to train machine learning models.
            </p>
            <p className="body-p">
              AI-assisted logic review of real user code stays switched off until a model provider with
              suitable zero-data-retention commercial terms is approved. When enabled, logic review can
              be turned off per project in project settings.
            </p>
          </div>

          {/* Section 4: Disclosure */}
          <div id="disclosure" style={{ borderTop: "1px solid var(--line)", paddingTop: "48px" }}>
            <span className="eyebrow">Section 04</span>
            <h2 className="section-h2" style={{ fontSize: "28px", marginBottom: "16px" }}>
              Vulnerability disclosure policy
            </h2>
            <p className="body-p" style={{ marginBottom: "16px" }}>
              If you discover a vulnerability in the KAIRO platform, please report it to our security
              team. We ask researchers to act in good faith, avoid privacy violations, and refrain from
              disrupting running services.
            </p>
            <p className="body-p">
              We commit to acknowledging received reports within 48 hours and providing an initial
              severity assessment within 7 business days.
            </p>
          </div>
          <aside className="security-contact" id="security-txt">
            <h2>Security contact</h2>
            <p>
              {contactEmail.endsWith(".example")
                ? "Example address only. Check security.txt before sending a disclosure."
                : "Send encrypted disclosures to the engineering security inbox."}
            </p>
            <button
              className="btn btn-secondary"
              type="button"
              onClick={handleCopyEmail}
              aria-label="Copy security email"
            >
              {contactEmail} {copied ? <Check size={16} /> : <Copy size={16} />}
            </button>
            <p>
              Target response times are 48 hours for acknowledgment and seven business days for
              assessment.
            </p>
            <Link href="/.well-known/security.txt">View security.txt →</Link>
          </aside>
        </article>
      </div>
    </div>
  );
}
