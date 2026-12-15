import { Contents } from "@/components/Contents";
import { Intake } from "@/components/Intake";

export const metadata = {
  title: "How It Works: KAIRO Access-Control Audit Walkthrough",
  description:
    "Long-form walkthrough of KAIRO access-control auditing: repository connection, static AST inventory, logic review, dynamic sandbox verification, and report synthesis.",
};

const sections = [
  { id: "step-1", title: "Connect a source" },
  { id: "step-2", title: "Map routes" },
  { id: "step-3", title: "Logic review" },
  { id: "step-4", title: "Sandbox verification" },
  { id: "step-5", title: "Read the report" },
  { id: "confidence-model", title: "Confidence model" },
  { id: "boundaries", title: "Operational boundaries" },
  { id: "glossary", title: "Glossary" },
];

export default function HowItWorksPage() {
  return (
    <div className="reader wrap">
      <header className="doc-title">
        <h1>How KAIRO works</h1>
        <p>Follow a repository from read-only intake to a finding you can verify.</p>
      </header>
      <div className="reading-grid">
        <Contents sections={sections} />
        <article className="prose">
          <section id="step-1" className="with-drawing">
            <div>
              <small>01 / Source</small>
              <h2>Connect a source</h2>
              <p>
                Authorize read-only archive access to a GitHub repository or upload a ZIP. KAIRO prepares
                a temporary snapshot. It never requests write access or changes Git history.
              </p>
            </div>
            <Intake />
          </section>
          <section id="step-2">
            <small>02 / Static analysis</small>
            <h2>Map routes and middleware</h2>
            <p>
              Tree-sitter parses the abstract syntax tree for Express, Next.js, FastAPI and Flask. The
              resulting route inventory connects handlers to middleware. Missing authentication on a
              write route is one signal to investigate.
            </p>
            <div className="paper-code">
              <b>Synthetic route inventory</b>
              <code>POST /api/orders · Auth absent</code>
              <code>GET /api/orders/:id · Auth detected</code>
              <code>DELETE /api/users/:id · Auth absent</code>
            </div>
          </section>
          <section id="step-3">
            <small>03 / Disabled for user code</small>
            <h2>Semantic logic review</h2>
            <p>
              This layer is designed to examine business rules and propose cases for verification.
              Middleware alone can’t establish whether a route checks ownership. For example, a reviewer
              might look for <code>order.user_id === session.user_id</code>.
            </p>
          </section>
          <section id="step-4">
            <small>04 / Dynamic analysis</small>
            <h2>Verify behavior in isolation</h2>
            <p>
              A temporary copy runs inside a gVisor sandbox. Synthetic requests test whether an action
              succeeds without authorization. The response provides evidence. Outbound internet access is
              blocked.
            </p>
          </section>
          <section id="step-5">
            <small>05 / Evidence</small>
            <h2>Read the report</h2>
            <p>
              Review each finding’s location, confidence and suggested fix. Severity describes potential
              impact. Confidence describes the evidence behind the finding.
            </p>
            <div className="paper-code">
              <b>Synthetic finding · KR-V01</b>
              <code>routes/orders.js:42 → POST /api/orders</code>
              <code>Unauthenticated request → 200 OK</code>
              <span>Require a session before creating an order, then re-check.</span>
            </div>
            <p>Export the report as SARIF 2.1.0, JSON or PDF.</p>
          </section>
          <div
            id="confidence-model"
            style={{ borderBottom: "1px solid var(--line)", paddingBottom: "64px" }}
          >
            <span className="eyebrow">Scoring rubric</span>
            <h2 className="section-h2" style={{ marginBottom: "16px" }}>
              The three-tier confidence model
            </h2>
            <p className="body-p" style={{ marginBottom: "24px" }}>
              KAIRO never presents speculative guesses as confirmed vulnerabilities. Every finding
              explicitly states its verification basis:
            </p>

            <div tabIndex={0} role="region" aria-label="Confidence table" style={{ overflowX: "auto" }}>
              <table
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                  textAlign: "left",
                  fontSize: "14px",
                }}
              >
                <thead>
                  <tr
                    style={{ borderBottom: "2px solid var(--line)", backgroundColor: "var(--sunken)" }}
                  >
                    <th
                      style={{ padding: "12px 16px", fontFamily: "var(--font-mono)", fontSize: "12px" }}
                    >
                      TIER
                    </th>
                    <th
                      style={{ padding: "12px 16px", fontFamily: "var(--font-mono)", fontSize: "12px" }}
                    >
                      VERIFICATION BASIS
                    </th>
                    <th
                      style={{ padding: "12px 16px", fontFamily: "var(--font-mono)", fontSize: "12px" }}
                    >
                      EXAMPLE CRITERIA
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr style={{ borderBottom: "1px solid var(--line)" }}>
                    <td
                      style={{
                        padding: "16px",
                        fontWeight: 600,
                        color: "var(--status-fixed)",
                        fontFamily: "var(--font-mono)",
                      }}
                    >
                      CONFIRMED
                    </td>
                    <td style={{ padding: "16px", color: "var(--text-2)", lineHeight: "1.5" }}>
                      Reproduced and confirmed by dynamic sandbox execution with an empirical HTTP
                      response payload.
                    </td>
                    <td
                      style={{
                        padding: "16px",
                        fontFamily: "var(--font-mono)",
                        fontSize: "12px",
                        color: "var(--muted)",
                      }}
                    >
                      Unauthenticated POST returned 200 OK
                    </td>
                  </tr>
                  <tr style={{ borderBottom: "1px solid var(--line)" }}>
                    <td
                      style={{
                        padding: "16px",
                        fontWeight: 600,
                        color: "var(--sev-high)",
                        fontFamily: "var(--font-mono)",
                      }}
                    >
                      LIKELY
                    </td>
                    <td style={{ padding: "16px", color: "var(--text-2)", lineHeight: "1.5" }}>
                      High static or logic confidence, but sandbox replay was unavailable or skipped due
                      to missing seed fixtures.
                    </td>
                    <td
                      style={{
                        padding: "16px",
                        fontFamily: "var(--font-mono)",
                        fontSize: "12px",
                        color: "var(--muted)",
                      }}
                    >
                      Raw SQL string concat without bindings
                    </td>
                  </tr>
                  <tr>
                    <td
                      style={{
                        padding: "16px",
                        fontWeight: 600,
                        color: "var(--muted)",
                        fontFamily: "var(--font-mono)",
                      }}
                    >
                      POSSIBLE
                    </td>
                    <td style={{ padding: "16px", color: "var(--text-2)", lineHeight: "1.5" }}>
                      Ambiguous code pattern detected that warrants review, but automatic analysis cannot
                      verify exploitability.
                    </td>
                    <td
                      style={{
                        padding: "16px",
                        fontFamily: "var(--font-mono)",
                        fontSize: "12px",
                        color: "var(--muted)",
                      }}
                    >
                      Custom auth wrapper with complex branches
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Operational Boundaries: Two-Column List */}
          <div id="boundaries" style={{ borderBottom: "1px solid var(--line)", paddingBottom: "64px" }}>
            <span className="eyebrow">Scope</span>
            <h2 className="section-h2" style={{ marginBottom: "20px" }}>
              Operational boundaries
            </h2>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
                gap: "24px",
              }}
            >
              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <div style={{ fontWeight: 600, fontSize: "15px", marginBottom: "4px" }}>
                  Offline Execution Only
                </div>
                <p style={{ fontSize: "14px", color: "var(--text-2)", margin: 0, lineHeight: "1.6" }}>
                  Dynamic tests run solely inside isolated sandboxes. Live production endpoints are never
                  contacted or scanned.
                </p>
              </div>
              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <div style={{ fontWeight: 600, fontSize: "15px", marginBottom: "4px" }}>
                  Blocked Internet Egress
                </div>
                <p style={{ fontSize: "14px", color: "var(--text-2)", margin: 0, lineHeight: "1.6" }}>
                  External dependencies like live SMS gateways, external OAuth endpoints, and payment
                  webhooks cannot execute.
                </p>
              </div>
              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <div style={{ fontWeight: 600, fontSize: "15px", marginBottom: "4px" }}>
                  15-Minute Hard Timeout
                </div>
                <p style={{ fontSize: "14px", color: "var(--text-2)", margin: 0, lineHeight: "1.6" }}>
                  Single scans hold a hard execution limit of 15 minutes before graceful termination to
                  prevent infinite loops.
                </p>
              </div>
              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <div style={{ fontWeight: 600, fontSize: "15px", marginBottom: "4px" }}>
                  Guaranteed Purge
                </div>
                <p style={{ fontSize: "14px", color: "var(--text-2)", margin: 0, lineHeight: "1.6" }}>
                  Temporary clone volumes are purged upon scan completion and never stored longer than 24
                  hours.
                </p>
              </div>
            </div>
          </div>

          {/* Glossary: Two-Column Definition List */}
          <div id="glossary">
            <span className="eyebrow">Terminology</span>
            <h2 className="section-h2" style={{ marginBottom: "20px" }}>
              Glossary
            </h2>
            <dl
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
                gap: "24px",
                margin: 0,
              }}
            >
              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <dt
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "13px",
                    fontWeight: 600,
                    color: "var(--accent-text)",
                    marginBottom: "4px",
                  }}
                >
                  AST (Abstract Syntax Tree)
                </dt>
                <dd style={{ margin: 0, fontSize: "14px", color: "var(--text-2)", lineHeight: "1.6" }}>
                  A hierarchical representation of program source code generated by parsers without
                  executing code.
                </dd>
              </div>

              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <dt
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "13px",
                    fontWeight: 600,
                    color: "var(--accent-text)",
                    marginBottom: "4px",
                  }}
                >
                  gVisor Application Kernel
                </dt>
                <dd style={{ margin: 0, fontSize: "14px", color: "var(--text-2)", lineHeight: "1.6" }}>
                  A secure user-space kernel that intercepts and sandboxes container system calls,
                  preventing container escapes.
                </dd>
              </div>

              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <dt
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "13px",
                    fontWeight: 600,
                    color: "var(--accent-text)",
                    marginBottom: "4px",
                  }}
                >
                  IDOR
                </dt>
                <dd style={{ margin: 0, fontSize: "14px", color: "var(--text-2)", lineHeight: "1.6" }}>
                  Insecure Direct Object Reference; a flaw where an application provides direct access to
                  objects based on user-supplied input.
                </dd>
              </div>

              <div style={{ padding: "16px 0", borderTop: "1px solid var(--line)" }}>
                <dt
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "13px",
                    fontWeight: 600,
                    color: "var(--accent-text)",
                    marginBottom: "4px",
                  }}
                >
                  SARIF
                </dt>
                <dd style={{ margin: 0, fontSize: "14px", color: "var(--text-2)", lineHeight: "1.6" }}>
                  Static Analysis Results Interchange Format; the OASIS JSON standard for sharing static
                  analysis outputs with tools.
                </dd>
              </div>
            </dl>
          </div>
        </article>
      </div>
    </div>
  );
}
