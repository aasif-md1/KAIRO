"use client";

import React, { useEffect, useRef, useState } from "react";
import { FileCode2, FolderOpen, GitBranch } from "lucide-react";

interface WorkflowStep {
  step: 1 | 2 | 3;
  num: string;
  title: string;
  desc: string;
}

const STEPS: WorkflowStep[] = [
  {
    step: 1,
    num: "01",
    title: "Connect your repository",
    desc: "Authorize read-only access via GitHub or upload a compressed project archive. KAIRO detects your framework and enumerates routes automatically.",
  },
  {
    step: 2,
    num: "02",
    title: "Map routes and test access",
    desc: "Static AST checks map missing guards and secrets, then an isolated sandbox tests requests. AI logic review is disabled.",
  },
  {
    step: 3,
    num: "03",
    title: "Evidence, fix, and re-check",
    desc: "Review the cited lines or request trace, apply a fix and run the scan again. Export the report as PDF, JSON or SARIF.",
  },
];

export function InteractiveHowItWorks() {
  const [activeStep, setActiveStep] = useState<1 | 2 | 3>(1);
  const stepRefs = useRef<(HTMLButtonElement | null)[]>([]);

  useEffect(() => {
    const els = stepRefs.current;
    if (!els.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (
            entry.isIntersecting &&
            window.matchMedia("(min-width: 901px) and (prefers-reduced-motion: no-preference)").matches
          ) {
            const idx = Number((entry.target as HTMLElement).dataset.step);
            if (idx === 1 || idx === 2 || idx === 3) {
              setActiveStep(idx);
            }
          }
        }
      },
      { rootMargin: "-35% 0px -45% 0px", threshold: 0.1 },
    );

    els.forEach((el) => el && observer.observe(el));
    return () => observer.disconnect();
  }, []);

  return (
    <div className="journey">
      <div>
        {STEPS.map((item, i) => (
          <button
            type="button"
            key={item.step}
            ref={(el) => {
              stepRefs.current[i] = el;
            }}
            data-step={item.step}
            aria-pressed={activeStep === item.step}
            onClick={() => setActiveStep(item.step)}
          >
            <small>{item.num}</small>
            <strong>{item.title}</strong>
            <span>{item.desc}</span>
          </button>
        ))}
      </div>
      <figure className="stage" data-step={activeStep}>
        <figcaption>
          <GitBranch size={18} /> Synthetic walkthrough
        </figcaption>
        <div className="trail">
          <div>
            <FolderOpen size={17} /> routes
          </div>
          <div>
            <FileCode2 size={17} /> orders.js <span>Line 42</span>
          </div>
          <svg viewBox="0 0 300 50" aria-hidden="true" preserveAspectRatio="none">
            <path
              d="M12 0V15Q12 25 22 25H140Q150 25 150 35V50"
              fill="none"
              stroke="var(--line-strong)"
              strokeDasharray="4 3"
            />
            {activeStep >= 2 && (
              <path
                className="trace"
                pathLength={1}
                d="M12 0V15Q12 25 22 25H140Q150 25 150 35V50"
                fill="none"
                stroke="var(--accent-text)"
                strokeWidth={2}
              />
            )}
          </svg>
          <div className="sample-request">
            <strong>POST</strong> /api/orders
          </div>
          <div className="sample-result">
            <code>Session absent</code>
            <span>→</span>
            <b>200 OK</b>
          </div>
          <div className="sample-report">
            <strong>KR-V01 · Missing authentication</strong>
            <p>Require a session before creating orders.</p>
            <code>Report formats · PDF / JSON / SARIF</code>
          </div>
        </div>
      </figure>
    </div>
  );
}
