import { ZoneDrawing } from "../TechnicalArt";
import React from "react";

export function DiagramArchitecture() {
  return (
    <div tabIndex={0} role="region" aria-label="Three-zone architecture"
      style={{
        backgroundColor: "var(--sunken)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius-card)",
        padding: "24px",
        overflowX: "auto",
      }}
    >
      <svg
        viewBox="0 0 880 330"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: "100%", height: "auto", minWidth: "650px", display: "block" }}
        aria-label="KAIRO three-zone security architecture"
      >
        {/* Zone 1: Client */}
        <rect x="20" y="2" width="240" height="308" rx="4" fill="var(--surface)" stroke="var(--line)" strokeWidth="1" />
        <g transform="translate(44 7) scale(.8)" color="var(--accent-text)"><ZoneDrawing type="client" /></g>
        <text x="35" y="115" fill="var(--accent-text)" fontSize="11" fontWeight="600" fontFamily="var(--font-mono)">
          ZONE 1: CLIENT
        </text>
        <text x="35" y="140" fill="var(--text)" fontSize="14" fontWeight="600" fontFamily="var(--font-sans)">
          User Browser
        </text>
        <rect x="35" y="160" width="210" height="40" rx="3" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
        <text x="45" y="185" fill="var(--text-2)" fontSize="12" fontFamily="var(--font-mono)">
          Next.js Static Shell
        </text>
        <rect x="35" y="215" width="210" height="40" rx="3" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
        <text x="45" y="240" fill="var(--text-2)" fontSize="12" fontFamily="var(--font-mono)">
          Encrypted Session Cookie
        </text>

        {/* Arrow Zone 1 to Zone 2 */}
        <line x1="260" y1="200" x2="310" y2="200" stroke="var(--accent)" strokeWidth="1.75" className="kairo-beam-path" />
        <polygon points="310,200 304,196 304,204" fill="var(--accent)" />
        <text x="285" y="190" fill="var(--muted)" fontSize="10" textAnchor="middle" fontFamily="var(--font-mono)">
          HTTPS
        </text>

        {/* Zone 2: Control Plane */}
        <rect x="320" y="2" width="240" height="308" rx="4" fill="var(--surface)" stroke="var(--line)" strokeWidth="1" />
        <g transform="translate(344 7) scale(.8)" color="var(--accent-text)"><ZoneDrawing type="data" /></g>
        <text x="335" y="115" fill="var(--accent-text)" fontSize="11" fontWeight="600" fontFamily="var(--font-mono)">
          ZONE 2: CONTROL PLANE
        </text>
        <text x="335" y="140" fill="var(--text)" fontSize="14" fontWeight="600" fontFamily="var(--font-sans)">
          API & Metadata Storage
        </text>
        <rect x="335" y="160" width="210" height="40" rx="3" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
        <text x="345" y="185" fill="var(--text-2)" fontSize="12" fontFamily="var(--font-mono)">
          FastAPI Backend Service
        </text>
        <rect x="335" y="215" width="210" height="40" rx="3" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
        <text x="345" y="240" fill="var(--text-2)" fontSize="12" fontFamily="var(--font-mono)">
          Isolated Multi-Tenant DB
        </text>

        {/* Arrow Zone 2 to Zone 3 */}
        <line x1="560" y1="200" x2="610" y2="200" stroke="var(--accent)" strokeWidth="1.75" className="kairo-beam-path" />
        <polygon points="610,200 604,196 604,204" fill="var(--accent)" />
        <text x="585" y="190" fill="var(--muted)" fontSize="10" textAnchor="middle" fontFamily="var(--font-mono)">
          Queue
        </text>

        {/* Zone 3: Execution Sandbox */}
        <rect x="620" y="2" width="240" height="308" rx="4" fill="var(--surface)" stroke="var(--line)" strokeWidth="1" />
        <g transform="translate(644 7) scale(.8)" color="var(--accent-text)"><ZoneDrawing type="sandbox" /></g>
        <text x="635" y="115" fill="var(--accent-text)" fontSize="11" fontWeight="600" fontFamily="var(--font-mono)">
          ZONE 3: SANDBOX
        </text>
        <text x="635" y="140" fill="var(--text)" fontSize="14" fontWeight="600" fontFamily="var(--font-sans)">
          Ephemeral Worker Node
        </text>
        <rect x="635" y="160" width="210" height="40" rx="3" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
        <text x="645" y="185" fill="var(--text-2)" fontSize="12" fontFamily="var(--font-mono)">
          gVisor Application Kernel
        </text>
        <rect x="635" y="215" width="210" height="40" rx="3" fill="var(--sunken)" stroke="var(--line)" strokeWidth="1" />
        <text x="645" y="240" fill="var(--text-2)" fontSize="12" fontFamily="var(--font-mono)">
          Zero DB Credentials
        </text>
        <text x="635" y="285" fill="var(--accent-text)" fontSize="11" fontFamily="var(--font-mono)">
          No egress internet access
        </text>
      </svg>
    </div>
  );
}
