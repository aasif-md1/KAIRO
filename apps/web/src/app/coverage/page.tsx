"use client";

import React, { useState, useEffect } from "react";
import { Search } from "lucide-react";

import { SeverityLabel } from "@/components/SeverityLabel";

import { RULES } from "@/components/coverageRules";

export default function CoveragePage() {
  const [selectedRuleId, setSelectedRuleId] = useState("KR-V01");
  const [activeCategory, setActiveCategory] = useState<string>("all");
  const [activeSeverity, setActiveSeverity] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [codeMode, setCodeMode] = useState<"vulnerable" | "fixed">("vulnerable");

  // Read URL hash on load
  useEffect(() => {
    const handleHash = () => {
      const hash = window.location.hash.replace("#", "");
      if (hash && RULES.some((r) => r.id === hash)) {
        setSelectedRuleId(hash);
      }
    };
    handleHash();
    window.addEventListener("hashchange", handleHash);
    return () => window.removeEventListener("hashchange", handleHash);
  }, []);

  const handleSelectRule = (id: string) => {
    setSelectedRuleId(id);
    window.location.hash = id;
    setCodeMode("vulnerable");
  };

  const filteredRules = RULES.filter((r) => {
    if (activeCategory !== "all" && r.category !== activeCategory) return false;
    if (activeSeverity !== "all" && r.severity !== activeSeverity) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const match =
        r.id.toLowerCase().includes(q) ||
        r.name.toLowerCase().includes(q) ||
        r.cwe.toLowerCase().includes(q) ||
        r.description.toLowerCase().includes(q);
      if (!match) return false;
    }
    return true;
  });

  const selectedRule = RULES.find((r) => r.id === selectedRuleId) || RULES[0];
  const currentIndex = RULES.findIndex((r) => r.id === selectedRule.id);
  const prevRule = currentIndex > 0 ? RULES[currentIndex - 1] : null;
  const nextRule = currentIndex < RULES.length - 1 ? RULES[currentIndex + 1] : null;

  function focusOnMobile(id: string) {
    if (matchMedia("(max-width: 850px)").matches) {
      document.getElementById(id)?.focus({ preventScroll: true });
      document.getElementById(id)?.scrollIntoView({ block: "start" });
    }
  }

  return (
    <div className="wrap explorer">
      <div className="doc-title">
        <h1>Vulnerability coverage</h1>
        <p>13 rules across four categories. AI-assisted logic review is disabled for user code.</p>
      </div>
      <div className="filters" id="filters">
        <label>
          <Search size={19} />
          <input
            type="search"
            aria-label="Search rules"
            placeholder="Search rules, CWE or keyword"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </label>
        <select
          className="select"
          aria-label="Severity"
          value={activeSeverity}
          onChange={(e) => setActiveSeverity(e.target.value)}
        >
          <option value="all">All severities</option>
          {["critical", "high", "medium", "low"].map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
        <button
          className="btn btn-secondary"
          onClick={() => {
            setSearchQuery("");
            setActiveCategory("all");
            setActiveSeverity("all");
          }}
        >
          Reset
        </button>
      </div>
      <div className="choices" role="group" aria-label="Rule category">
        {Object.entries({
          all: "All",
          access_control: "Access control",
          secrets: "Secrets",
          injection: "Injection",
          config: "Configuration",
        }).map(([cat, label]) => (
          <button key={cat} aria-pressed={activeCategory === cat} onClick={() => setActiveCategory(cat)}>
            {label}
          </button>
        ))}
      </div>
      <div className="browser-grid">
        <div id="results" tabIndex={-1}>
          <p role="status">
            {filteredRules.length} of {RULES.length} rules
          </p>
          {filteredRules.length === 0 && (
            <p>No matching rules. Clear the search or reset your filters.</p>
          )}
          {filteredRules.map((rule) => (
            <button
              key={rule.id}
              aria-pressed={rule.id === selectedRule.id}
              onClick={() => {
                handleSelectRule(rule.id);
                focusOnMobile("rule-detail");
              }}
            >
              <code>{rule.id}</code>
              <SeverityLabel severity={rule.severity} />
              <span>{rule.name}</span>
            </button>
          ))}
        </div>
        <article id="rule-detail" tabIndex={-1} aria-label="Selected rule">
          <button className="back-list btn btn-secondary" onClick={() => focusOnMobile("results")}>
            ↑ Back to rules
          </button>
          <div aria-live="polite">
            {!filteredRules.includes(selectedRule) && (
              <p className="outside-filter">Selected rule is outside the current results.</p>
            )}
            <div className="rule-meta">
              <code>
                {selectedRule.id} · {selectedRule.layer}
                {selectedRule.layer === "Logic" && " (disabled)"}
              </code>
              <SeverityLabel severity={selectedRule.severity} />
            </div>
            <h2>{selectedRule.name}</h2>
            <p>{selectedRule.description}</p>
          </div>
          <div className="choices" role="group" aria-label="Code example">
            <button aria-pressed={codeMode === "vulnerable"} onClick={() => setCodeMode("vulnerable")}>
              Vulnerable
            </button>
            <button aria-pressed={codeMode === "fixed"} onClick={() => setCodeMode("fixed")}>
              Remediated
            </button>
          </div>
          <div className="editor">
            <pre tabIndex={0} aria-label="Example code">
              <code>
                {(codeMode === "vulnerable" ? selectedRule.vulnerableCode : selectedRule.fixedCode)
                  .split("\n")
                  .map((line, i) => (
                    <span key={i} className={line.trimStart().startsWith("//") ? "comment" : undefined}>
                      <i aria-hidden="true">{i + 1}</i>
                      {line}
                      {"\n"}
                    </span>
                  ))}
              </code>
            </pre>
          </div>
          <h3>How KAIRO detects it</h3>
          <p>{selectedRule.detection}</p>
          <p>
            <a
              href={
                "https://cwe.mitre.org/data/definitions/" +
                selectedRule.cwe.replace("CWE-", "") +
                ".html"
              }
              target="_blank"
              rel="noopener noreferrer"
            >
              {selectedRule.cwe} ↗
            </a>{" "}
            · OWASP {selectedRule.owasp}
          </p>
          <div className="rule-meta">
            {prevRule && (
              <button
                className="btn btn-secondary"
                onClick={() => {
                  handleSelectRule(prevRule.id);
                  focusOnMobile("rule-detail");
                }}
              >
                ← {prevRule.id}
              </button>
            )}
            {nextRule && (
              <button
                className="btn btn-secondary"
                onClick={() => {
                  handleSelectRule(nextRule.id);
                  focusOnMobile("rule-detail");
                }}
              >
                {nextRule.id} →
              </button>
            )}
          </div>
        </article>
      </div>
    </div>
  );
}
