"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowUpRight } from "lucide-react";
import { BrandLogo } from "./BrandLogo";
import { Menu, X } from "lucide-react";

interface HeaderProps {
  user?: {
    login: string;
    avatar_url?: string;
  } | null;
}

export function Header({ user }: HeaderProps) {
  const pathname = usePathname();
  const isWorkspace =
    pathname?.startsWith("/projects") ||
    pathname?.startsWith("/scans") ||
    pathname?.startsWith("/welcome");
  const isAuthPage = pathname === "/sign-in";
  const [scrolled, setScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const menuButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 4);
    };
    window.addEventListener("scroll", handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  // Close mobile menu on route change
  useEffect(() => {
    setMobileMenuOpen(false);
  }, [pathname]);

  // Handle focus trap and escape key in mobile menu
  useEffect(() => {
    if (!mobileMenuOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMobileMenuOpen(false);
        menuButtonRef.current?.focus();
      } else if (e.key === "Tab" && menuRef.current) {
        const focusables = menuRef.current.querySelectorAll<HTMLElement>(
          'a[href], button, input, [tabindex]:not([tabindex="-1"])',
        );
        if (focusables.length === 0) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];

        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";

    // Focus first element in menu
    const firstFocusable = menuRef.current?.querySelector<HTMLElement>(
      'a[href], button, [tabindex]:not([tabindex="-1"])',
    );
    firstFocusable?.focus();

    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [mobileMenuOpen]);

  const navLinks = isWorkspace
    ? [
        { href: "/projects", label: "Projects" },
        { href: "/projects/new", label: "New Project" },
        { href: "/coverage", label: "Coverage" },
        { href: "/how-it-works", label: "How it works" },
      ]
    : [
        { href: "/how-it-works", label: "How it works" },
        { href: "/coverage", label: "Coverage" },
        { href: "/security", label: "Security" },
        { href: "/about", label: "About" },
      ];

  useEffect(() => {
    const desktop = matchMedia("(min-width: 900px)");
    const close = () => setMobileMenuOpen(false);
    desktop.addEventListener("change", close);
    return () => desktop.removeEventListener("change", close);
  }, []);

  const links = navLinks.map((item) => (
    <Link
      key={item.href}
      href={item.href}
      aria-current={pathname === item.href ? "page" : undefined}
      onClick={() => setMobileMenuOpen(false)}
    >
      {item.label}
    </Link>
  ));
  const action = isWorkspace ? (
    <Link href="/contact">
      Help <ArrowUpRight size={15} />
    </Link>
  ) : user ? (
    <Link className="utility" href="/projects">
      Dashboard <ArrowUpRight size={16} />
    </Link>
  ) : isAuthPage ? (
    <Link href="/">Back to home</Link>
  ) : (
    <Link href="/sign-in" className="utility">
      Sign in <ArrowUpRight size={17} />
    </Link>
  );

  return (
    <header
      className="mast"
      data-stuck={scrolled}
      data-work={isWorkspace || pathname.startsWith("/s/")}
      data-preview={pathname.startsWith("/internal-assets")}
    >
      <div className="wrap mast-in">
        <Link href="/" aria-label="KAIRO home" className="brand-link">
          <BrandLogo height={32} />
        </Link>
        <nav aria-label="Primary navigation">{links}</nav>
        <div className="mast-end">{action}</div>
        <button
          type="button"
          className="open-nav"
          ref={menuButtonRef}
          aria-expanded={mobileMenuOpen}
          aria-controls={mobileMenuOpen ? "mobile-navigation-drawer" : undefined}
          aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
        >
          {mobileMenuOpen ? <X /> : <Menu />} Menu
        </button>
      </div>
      {mobileMenuOpen && (
        <div
          id="mobile-navigation-drawer"
          ref={menuRef}
          role="dialog"
          aria-modal="true"
          aria-label="Navigation menu"
        >
          <button
            className="open-nav"
            onClick={() => {
              setMobileMenuOpen(false);
              menuButtonRef.current?.focus();
            }}
          >
            <X /> Close
          </button>
          <nav aria-label="Mobile navigation">{links}</nav>
          <div onClick={() => setMobileMenuOpen(false)}>{action}</div>
        </div>
      )}
    </header>
  );
}
