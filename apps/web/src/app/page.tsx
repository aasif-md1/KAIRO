import Link from "next/link";
import { ArrowDown, ArrowUpRight, GitBranch, Clock3, FileSearch, Box } from "lucide-react";
import { GitMark } from "@/components/GitMark";
import { ProblemExplainer } from "@/components/ProblemExplainer";
import { TabbedCoverage } from "@/components/TabbedCoverage";
import { FAQAccordion } from "@/components/FAQAccordion";
import { HeroStage } from "@/components/stages/HeroStage";
import { LayerDiagram } from "@/components/stages/LayerDiagram";
import { InteractiveHowItWorks } from "@/components/InteractiveHowItWorks";
import { RepoScanVisualizer } from "@/components/RepoScanVisualizer";
import { DiagramArchitecture } from "@/components/diagrams/DiagramArchitecture";

export const metadata = {
  title: "KAIRO: Access-Control and Secret Audit Platform",
  description:
    "Automated access-control, IDOR, and secret audit platform for Express, Next.js, FastAPI, and Flask web applications.",
};

export default function HomePage() {
  return (
    <div className="story">
      <section className="wrap cover">
        <div className="argument">
          <div className="legend">Application security audit</div>
          <h1>
            Catch access flaws <em>before you ship.</em>
          </h1>
          <p>
            KAIRO checks AI-built web apps for missing permissions and exposed secrets. See the code
            behind each finding and how to fix it.
          </p>
          <div className="actions">
            <Link href="/sign-in" className="btn btn-primary" id="hero-cta-github">
              <GitMark /> Continue with GitHub
            </Link>
            <a href="#how-it-works" className="btn btn-secondary" id="hero-cta-how-it-works">
              How it works <ArrowDown size={17} />
            </a>
          </div>
          <small>Read-only access · No tracking cookies</small>
        </div>
        <HeroStage />
      </section>
      <div className="facts">
        <div className="wrap">
          <span>
            <FileSearch />
            13 flaw classes
          </span>
          <span>
            <GitBranch />
            Read-only GitHub
          </span>
          <span>
            <Clock3 />
            24h source limit
          </span>
          <span>
            <Box />
            Isolated tests
          </span>
          <span>Express · Next.js · FastAPI · Flask</span>
        </div>
      </div>
      <section className="wrap chapter">
        <div className="intro">
          <div>
            <div className="legend">Authorization example</div>
            <h2>Signed in. But whose invoice?</h2>
          </div>
          <p>
            Two users belong to different companies. Both can sign in. Switch the ownership check to see
            which records the same request can reach.{" "}
            <a href="https://owasp.org/Top10/A01_2021-Broken_Access_Control/">Broken access control ↗</a>
          </p>
        </div>
        <ProblemExplainer />
      </section>
      <section id="how-it-works" className="wrap chapter">
        <div className="intro">
          <h2>From source to evidence.</h2>
          <Link href="/how-it-works">Read the walkthrough →</Link>
        </div>
        <InteractiveHowItWorks />
        <div className="split">
          <div>
            <h3>Inside the audit</h3>
            <LayerDiagram />
          </div>
          <RepoScanVisualizer />
        </div>
      </section>
      <section className="wrap chapter split">
        <div>
          <div className="legend">Coverage</div>
          <h2>What gets checked?</h2>
          <p>
            A clean report tells you which checks ran. It can’t guarantee your application is secure.
          </p>
        </div>
        <TabbedCoverage />
      </section>
      <section className="ink">
        <div className="wrap chapter">
          <div className="intro">
            <h2>Your code stays in isolation.</h2>
            <p>
              Tests run in a separate gVisor sandbox. Source snapshots are deleted at scan completion,
              within 24 hours at most. Code and reports are never used to train models.
            </p>
          </div>
          <DiagramArchitecture />
          <Link href="/security">Explore the security architecture →</Link>
        </div>
      </section>
      <section className="wrap chapter split scope">
        <div>
          <h2>Audit boundaries</h2>
          <p>Automated checks complement manual penetration testing. They don’t certify compliance.</p>
          <p>
            Tests never target your production site. The offline sandbox can’t complete external OAuth
            redirects, SMS verification or live payment webhooks.
          </p>
        </div>
        <div>
          <h3>Available today</h3>
          <p>
            Static route analysis, isolated tests and evidence with confidence ratings. Review findings
            in the app or export PDF, JSON and SARIF reports.
          </p>
          <h3>Planned work</h3>
          <p>
            Pull request checks and commit statuses, Django, Rails and Go Chi support, verified staging
            replay with synthetic data, and team workspaces with roles.
          </p>
        </div>
      </section>
      <section className="wrap chapter split">
        <h2>Common questions</h2>
        <FAQAccordion />
      </section>
      <div className="ink">
        <div className="wrap closing">
          <h2>Audit your application.</h2>
          <Link href="/sign-in" className="btn btn-primary">
            Continue with GitHub <ArrowUpRight size={18} />
          </Link>
        </div>
      </div>
    </div>
  );
}
