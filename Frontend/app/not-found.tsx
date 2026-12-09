
"use client";

import Link from "next/link";
import { FileQuestion, ArrowLeft, ArrowUpRight } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";

export default function NotFound() {
  const shouldReduceMotion = useReducedMotion();

  return (
    <main className="relative flex min-h-screen w-full items-center justify-center overflow-hidden border-t border-border bg-background px-6 text-foreground">

      {/* Background Grid */}
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30" />

      <motion.div
        initial={
          shouldReduceMotion
            ? false
            : { opacity: 0, y: 20 }
        }
        animate={{ opacity: 1, y: 0 }}
        transition={{
          duration: shouldReduceMotion ? 0 : 0.7,
          ease: [0.22, 1, 0.36, 1],
        }}
        className="relative z-10 mx-auto flex w-full max-w-lg flex-col items-center text-center"
      >
        {/* Error Icon */}
        <div className="mb-8 flex h-16 w-16 items-center justify-center border border-border bg-muted/30">
          <FileQuestion
            size={28}
            strokeWidth={1.4}
            className="text-muted-foreground"
          />
        </div>

        {/* Error Code */}
        <p className="font-mono text-8xl font-bold tracking-tighter text-foreground sm:text-9xl">
          404
        </p>

        <div className="mt-5 flex items-center gap-3">
          <span className="h-px w-8 bg-border" />
          <span className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-muted-foreground">
            Page Not Found
          </span>
          <span className="h-px w-8 bg-border" />
        </div>

        {/* Description */}
        <h1 className="mt-6 text-2xl font-bold tracking-tight sm:text-3xl">
          Looks like you&apos;re lost.
        </h1>

        <p className="mt-4 max-w-md text-sm leading-7 text-muted-foreground sm:text-base">
          The page you&apos;re looking for doesn&apos;t exist or may have been
          moved to another address.
        </p>

        {/* Back Home */}
        <Link
          href="/"
          className="group mt-9 inline-flex h-12 items-center gap-3 border border-foreground bg-foreground px-6 text-xs font-semibold uppercase tracking-[0.12em] text-background transition-colors duration-200 hover:bg-background hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-foreground focus-visible:ring-offset-2 focus-visible:ring-offset-background"
        >
          <ArrowLeft
            size={15}
            className="transition-transform duration-200 group-hover:-translate-x-1"
          />
          Back to Home
          <ArrowUpRight
            size={14}
            className="transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5"
          />
        </Link>

        {/* Footer Note */}
        <div className="mt-12 flex items-center gap-2 border-t border-border pt-5">
          <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            Error 404
          </span>
          <span className="h-1 w-1 rounded-full bg-border" />
          <span className="text-xs text-muted-foreground">
            Lost your way? Let&apos;s get you back on track.
          </span>
        </div>
      </motion.div>
    </main>
  );
}
