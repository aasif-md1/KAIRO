"use client";

import React, { useState } from "react";
import Link from "next/link";
import { SeverityLabel } from "./SeverityLabel";

import { RULES } from "./coverageRules";

export function TabbedCoverage() {
  const [activeTab, setActiveTab] = useState<string>("access");

  const categories = {
    access: {
      label: "Access control",
      rules: RULES.filter((rule) => rule.category === "access_control"),
    },
    secrets: { label: "Secrets and tokens", rules: RULES.filter((rule) => rule.category === "secrets") },
    input: { label: "Input and queries", rules: RULES.filter((rule) => rule.category === "injection") },
    config: { label: "Configuration", rules: RULES.filter((rule) => rule.category === "config") },
  };

  return (
    <div className="catalog-mini">
      <div role="group" aria-label="Vulnerability categories" className="choices">
        {Object.entries(categories).map(([key, data]) => (
          <button
            key={key}
            type="button"
            aria-pressed={activeTab === key}
            onClick={() => setActiveTab(key)}
          >
            {data.label}
          </button>
        ))}
      </div>
      <div aria-live="polite">
        {categories[activeTab as keyof typeof categories].rules.map((rule) => (
          <Link key={rule.id} href={"/coverage#" + rule.id}>
            <code>{rule.id}</code>
            <span>{rule.name}</span>
            <SeverityLabel severity={rule.severity} />
          </Link>
        ))}
      </div>
      <Link href="/coverage">Explore all 13 rules →</Link>
    </div>
  );
}
