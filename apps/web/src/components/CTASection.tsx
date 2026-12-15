import React from "react";
import Link from "next/link";
import { Container } from "./Container";

interface CTASectionProps {
  title?: string;
  lead?: string;
}

export function CTASection({
  title = "Check your app before your users do.",
  lead = "KAIRO scans your code, runs your routes in an isolated sandbox, and delivers proof-backed access-control findings.",
}: CTASectionProps) {
  return (
    <section className="section section-inverted" style={{ position: "relative", overflow: "hidden" }}>
      <svg className="closing-circuit inverted-accent" aria-hidden="true" viewBox="0 0 420 268" fill="none">
        <g stroke="currentColor">
          {Array.from({length: 10}, (_, i) => (
            <path key={i} opacity={i===4 ? 1 : .32} strokeWidth={i===4 ? 2 : 1}
              d={`M${30+i*7} 268v-40l95-95h90l58-58V0`} />
          ))}
          {[0,1,2].map(i => (
            <g key={i} transform={`translate(${32+i*107} ${177-i*61})`}>
              <path fill="var(--bg)" stroke="var(--text)" d="m0 34 62-31 62 31v14L62 79 0 48Z" />
              <path stroke="var(--text)" d="m0 34 62 31 62-31M62 65v14" />
              <path fill="var(--accent)" d="m14 34 48-24 48 24-48 24Z" />
              <g stroke="var(--on-accent)" strokeWidth={3} strokeLinejoin="round">
                {i===0 ? <path d="m45 26 30 15m-40-10 30 15m-10-25 30 15" /> :
                  i===1 ? <path d="m45 33 10-5m-10 5 10 5m24-5-10-5m10 5-10 5M59 43l6-20" /> :
                  <path d="m43 34 13 7 26-14" />}
              </g>
            </g>
          ))}
        </g>
      </svg>

      <Container style={{ position: "relative", zIndex: 1 }}>
        <div style={{ maxWidth: "760px" }}>
          <h2
            style={{
              fontSize: "clamp(32px, 4vw, 48px)",
              fontWeight: 600,
              lineHeight: 1.12,
              letterSpacing: "-0.02em",
              marginBottom: "16px",
            }}
          >
            {title}
          </h2>
          <p
            style={{
              fontSize: "18px",
              lineHeight: 1.6,
              opacity: 0.85,
              marginBottom: "32px",
            }}
          >
            {lead}
          </p>
          <div>
            <Link
              href="/sign-in"
              className="btn btn-primary"
              style={{
                height: "48px",
                padding: "0 24px",
                fontSize: "15px",
                fontWeight: 600,
                display: "inline-flex",
                alignItems: "center",
                gap: "8px",
                textDecoration: "none",
              }}
            >
              <svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
                <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.012 8.012 0 0 0 16 8c0-4.42-3.58-8-8-8z" />
              </svg>
              <span>Continue with GitHub</span>
            </Link>
          </div>
        </div>
      </Container>
    </section>
  );
}
