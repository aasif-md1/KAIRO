"use client";

import React, { useEffect, useRef, useState } from "react";
import { WalkthroughStage } from "./stages/WalkthroughStage";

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
    title: "Three-layer security audit",
    desc: "Static AST checks map missing guards and secrets, semantic logic review traces ownership checks, and the isolated sandbox replays real HTTP requests.",
  },
  {
    step: 3,
    num: "03",
    title: "Evidence, fix, and re-check",
    desc: "Every finding cites the exact file, line range, and HTTP trace alongside targeted remediation code. Re-run scans to confirm fixes.",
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
          if (entry.isIntersecting) {
            const idx = Number((entry.target as HTMLElement).dataset.step);
            if (idx === 1 || idx === 2 || idx === 3) {
              setActiveStep(idx);
            }
          }
        }
      },
      { rootMargin: "-35% 0px -45% 0px", threshold: 0.1 }
    );

    els.forEach((el) => el && observer.observe(el));
    return () => observer.disconnect();
  }, []);

  return (
    <div className="grid-12" style={{ alignItems: "start", gap: "32px" }}>
      {/* Left 5 Columns: Step Selector & Scroll Triggers */}
      <div className="col-5" style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
        {STEPS.map((item, i) => {
          const isActive = activeStep === item.step;
          return (
            <button
              key={item.step}
              ref={(el) => {
                stepRefs.current[i] = el;
              }}
              data-step={item.step}
              type="button"
              onClick={() => setActiveStep(item.step)}
              aria-pressed={isActive}
              style={{
                padding: "20px 24px",
                borderRadius: "var(--radius-card)",
                border: isActive ? "1.5px solid var(--accent)" : "1px solid var(--line)",
                backgroundColor: isActive ? "var(--bg)" : "transparent",
                textAlign: "left",
                cursor: "pointer",
                transition: "border-color var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease)",
              }}
            >
              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "12px",
                  fontWeight: 600,
                  color: isActive ? "var(--accent-text)" : "var(--muted)",
                  marginBottom: "6px",
                }}
              >
                STEP {item.num}
              </div>
              <h3 className="section-h3" style={{ fontSize: "19px", marginBottom: "8px" }}>
                {item.title}
              </h3>
              <p className="body-p" style={{ fontSize: "15px", margin: 0 }}>
                {item.desc}
              </p>
            </button>
          );
        })}
      </div>

      {/* Right 7 Columns: Sticky Product Stage */}
      <div className="col-7 kairo-sticky-col">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "10px",
            fontFamily: "var(--font-mono)",
            fontSize: "11px",
            color: "var(--muted)",
          }}
        >
          <span>ACTIVE STAGE // STEP 0{activeStep} OF 03</span>
          <div style={{ display: "flex", gap: "4px" }}>
            {([1, 2, 3] as const).map((s) => (
              <span
                key={s}
                style={{
                  width: s === activeStep ? "20px" : "8px",
                  height: "4px",
                  borderRadius: "2px",
                  backgroundColor: s === activeStep ? "var(--accent)" : "var(--line)",
                  transition: "width 200ms ease, background-color 200ms ease",
                }}
              />
            ))}
          </div>
        </div>
        <WalkthroughStage step={activeStep} />
      </div>
    </div>
  );
}
