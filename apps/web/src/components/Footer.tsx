"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { BrandLogo } from "./BrandLogo";
import { AppearanceControl } from "./AppearanceControl";

export function Footer() {
  const pathname = usePathname();
  const isCompact =
    pathname?.startsWith("/projects") ||
    pathname?.startsWith("/scans") ||
    pathname?.startsWith("/welcome") ||
    pathname === "/sign-in";

  return (
    <footer className="site-foot">
      <div className="wrap">
        <div className="foot-line">
          <Link href="/" aria-label="KAIRO home" className="brand-link">
            <BrandLogo
              variant={pathname === "/" ? "footer" : "navbar"}
              height={pathname === "/" ? 52 : 25}
            />
          </Link>
          <nav aria-label="Footer">
            {!isCompact && (
              <>
                <Link href="/how-it-works">How it works</Link>
                <Link href="/coverage">Coverage</Link>
                <Link href="/about">About</Link>
                <Link href="/sign-in">Sign in</Link>
              </>
            )}
            <Link href="/security">Security</Link>
            <Link href="/contact">Contact</Link>
            <Link href="/privacy">Privacy</Link>
            <Link href="/terms">Terms</Link>
            <Link href="/licenses">Licenses</Link>
          </nav>
          <AppearanceControl />
        </div>
        <div className="foot-base">
          <span>© 2026 KAIRO</span>
          {!isCompact && (
            <>
              <Link href="/security#disclosure">Responsible disclosure</Link>
              <Link href="/security#security-txt">security.txt</Link>
            </>
          )}
        </div>
      </div>
    </footer>
  );
}
