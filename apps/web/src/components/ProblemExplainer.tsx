"use client";

import React, { useState } from "react";
import { Check, Copy } from "lucide-react";

export function ProblemExplainer() {
  const [hasCheck, setHasCheck] = useState(false);
  const [copied, setCopied] = useState(false);

  const codeText = hasCheck
    ? `// Route handler\napp.get('/invoices/:id', auth, async (req, res) => {\n  const invId = req.params.id;\n  // Verified ownership check\n  const inv = await db.invoices.findFirst({\n    where: { id: invId, tenantId: req.user.tenantId }\n  });\n  if (!inv) return res.status(404).send();\n  res.json(inv);\n});`
    : `// Route handler\napp.get('/invoices/:id', auth, async (req, res) => {\n  const invId = req.params.id;\n  // Missing tenant ownership check\n  const inv = await db.invoices.findFirst({\n    where: { id: invId }\n  });\n  res.json(inv);\n});`;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(codeText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API unavailable
    }
  };

  return (
    <div className="lab">
      <div className="choices" role="group" aria-label="Ownership check">
        <button aria-pressed={!hasCheck} onClick={() => setHasCheck(false)}>
          Without ownership check
        </button>
        <button aria-pressed={hasCheck} onClick={() => setHasCheck(true)}>
          With ownership check
        </button>
      </div>
      <div className="lab-grid">
        <div className="editor">
          <div>
            routes/invoices.js{" "}
            <button onClick={handleCopy}>
              {copied ? <Check size={16} /> : <Copy size={16} />} {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <pre tabIndex={0} aria-label="Route handler">
            {codeText.split("\n").map((line, i) => (
              <span key={i} data-lit={line.includes("where:")}>
                <i>{i + 1}</i>
                {line}
                {"\n"}
              </span>
            ))}
          </pre>
        </div>
        <ol key={String(hasCheck)} aria-live="polite">
          <li>
            User B requests User A’s invoice<code>GET /invoices/inv_userA_901</code>
          </li>
          <li>
            Session authenticated<code>tenant_beta</code>
          </li>
          <li>
            {hasCheck ? "Check invoice and tenant" : "Look up invoice by ID alone"}
            <code>{hasCheck ? "Tenant mismatch" : "Ownership unchecked"}</code>
          </li>
          <li className={hasCheck ? "safe" : "unsafe"}>
            {hasCheck ? "404 Not Found" : "200 OK"}
            <p>
              {hasCheck
                ? "The query returns no invoice. User A’s data stays private."
                : "User B receives User A’s invoice despite belonging to a different tenant."}
            </p>
          </li>
        </ol>
      </div>
    </div>
  );
}
