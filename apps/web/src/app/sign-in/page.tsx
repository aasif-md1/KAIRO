import React, { Suspense } from "react";
import Link from "next/link";
import { BrandLogo } from "@/components/BrandLogo";
import { GitMark } from "@/components/GitMark";

export const metadata = {
  title: "Sign in to KAIRO",
  description: "Connect your GitHub account to access KAIRO security audits.",
};

function SignInContent({ error }: { error?: string }) {
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const getErrorMessage = (errCode?: string) => {
    switch (errCode) {
      case "E-04":
        return "Authentication declined: GitHub authorization was cancelled or denied.";
      case "E-05":
        return "Session expired: Your GitHub authorization token has expired. Please sign in again.";
      case "E-06":
        return "Authentication failure: An error occurred communicating with GitHub.";
      default:
        return null;
    }
  };

  const errorMessage = getErrorMessage(error);

  return (
    <div className="login">
      <section>
        <BrandLogo variant="footer" height={66} />
        <h1>Sign in to KAIRO</h1>
        <p>Use your GitHub identity to access your projects and audit reports.</p>
        {errorMessage && (
          <div role="alert" className="login-error">
            <strong>{error}:</strong> {errorMessage}
          </div>
        )}
        <a href={`${apiBase}/auth/github/start`} className="btn btn-primary">
          <GitMark /> Continue with GitHub
        </a>
        <p>
          Signing in verifies your identity only. You choose which repositories to authorize in a
          separate step.
        </p>
        <p>
          By signing in, you agree to our <Link href="/terms">Terms and Conditions</Link> and{" "}
          <Link href="/privacy">Privacy Policy</Link>.
        </p>
      </section>
    </div>
  );
}

export default async function SignInPage(props: { searchParams?: Promise<{ error?: string }> }) {
  const searchParams = props.searchParams ? await props.searchParams : undefined;
  return (
    <Suspense fallback={<div style={{ padding: "48px", textAlign: "center" }}>Loading...</div>}>
      <SignInContent error={searchParams?.error} />
    </Suspense>
  );
}
