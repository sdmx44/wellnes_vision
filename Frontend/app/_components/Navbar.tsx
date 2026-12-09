"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowUpRight, Menu, ScanLine, X } from "lucide-react";
import ThemeToggle from "./ThemeToggle";

export default function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navLinks = [
    { name: "Features", href: "/#features" },
    { name: "How It Works", href: "/#how-it-works" },
    { name: "Analysis", href: "/#analysis" },
    { name: "Results", href: "/#results" },
  ];

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/70 bg-background">
      {/* Desktop Navbar */}
      <div className="flex h-[60px] w-full items-center justify-between">
        {/* Left Side: Brand + Navigation */}
        <div className="flex h-full min-w-0 items-center">
          {/* Brand */}
          <Link
            href="/"
            aria-label="WellnessVision home"
            className="group flex h-full shrink-0 items-center gap-2 px-3 transition-colors sm:px-6"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center border border-border transition-colors group-hover:border-foreground">
              <ScanLine className="h-4 w-4 text-foreground" />
            </div>

            <span className="text-[11px] font-bold tracking-[0.1em] text-foreground min-[380px]:text-[13px] min-[380px]:tracking-[0.14em] sm:text-base sm:tracking-[0.16em]">
              WELLNESSVISION
            </span>
          </Link>

          {/* Navigation */}
          <nav className="hidden h-full items-center gap-7 pl-5 lg:flex">
            {navLinks.map((link) => (
              <Link
                key={link.name}
                href={link.href}
                className="whitespace-nowrap text-[12px] font-medium text-muted-foreground transition-colors hover:text-foreground"
              >
                {link.name}
              </Link>
            ))}
          </nav>
        </div>

        {/* Right Side: Theme + Dashboard */}
        <div className="hidden h-full shrink-0 items-center lg:flex">
          {/* Theme Toggle */}
          <div className="flex h-full items-center justify-center border-l border-border/70 px-5">
            <ThemeToggle />
          </div>

          {/* Dashboard */}
          <Link
            href="/dashboard"
            className="group flex h-full items-center justify-center gap-2 border-l border-border/70 px-6 text-[10px] font-semibold uppercase tracking-[0.12em] text-foreground transition-colors duration-200 hover:bg-foreground hover:text-background"
          >
            Open Dashboard
            <ArrowUpRight className="h-3.5 w-3.5 transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
          </Link>
        </div>

        {/* Mobile Actions */}
        <div className="flex h-full shrink-0 items-center justify-end gap-3 px-4 lg:hidden">
          <ThemeToggle />

          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            className="flex h-9 w-9 items-center justify-center border border-border text-foreground transition-colors hover:bg-muted"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? (
              <X className="h-4 w-4" />
            ) : (
              <Menu className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {/* Mobile Navigation */}
      {mobileMenuOpen && (
        <div className="border-t border-border/70 bg-background lg:hidden">
          <nav className="grid grid-cols-2">
            {navLinks.map((link) => (
              <Link
                key={link.name}
                href={link.href}
                onClick={() => setMobileMenuOpen(false)}
                className="group flex min-h-[56px] items-center justify-between border-b border-r border-border/70 px-5 transition-colors hover:bg-muted/50"
              >
                <span className="text-xs font-medium uppercase tracking-wider text-foreground">
                  {link.name}
                </span>

                <ArrowUpRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
              </Link>
            ))}
          </nav>

          <Link
            href="/dashboard"
            onClick={() => setMobileMenuOpen(false)}
            className="flex h-14 items-center justify-between border-b border-border/70 px-5 text-xs font-semibold uppercase tracking-widest text-foreground transition-colors hover:bg-muted/50"
          >
            Open Dashboard
            <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>
      )}
    </header>
  );
}
