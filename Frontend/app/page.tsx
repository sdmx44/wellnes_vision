
"use client";

import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";

import HeroSection from "./_components/HeroSection";
import FeaturesSection from "./_components/FeaturesSection";
import HowItWorksSection from "./_components/HowItWorksSection";
import AnalysisTypesSection from "./_components/AnalysisTypesSection";
import TechnologySection from "./_components/TechnologySection";
import ResultsSection from "./_components/ResultsSection";
import CtaSection from "./_components/CtaSection";
import Navbar from "./_components/Navbar";
import Footer from "./_components/Footer";

import CinematicIntro from "./_components/Cinematicintro";

const INTRO_STORAGE_KEY = "wellnessvision-intro-played";

function SectionReveal({
  children,
  delay = 0,
}: {
  children: React.ReactNode;
  delay?: number;
}) {
  const shouldReduceMotion = useReducedMotion();

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{
        once: true,
        amount: 0.12,
      }}
      transition={{
        duration: shouldReduceMotion ? 0 : 0.7,
        delay: shouldReduceMotion ? 0 : delay,
        ease: [0.22, 1, 0.36, 1],
      }}
    >
      {children}
    </motion.div>
  );
}

export default function Home() {
  const shouldReduceMotion = useReducedMotion();

  const [mounted, setMounted] = useState(false);
  const [introDone, setIntroDone] = useState(false);

  useEffect(() => {
    setMounted(true);

    try {
      const alreadyPlayed =
        sessionStorage.getItem(INTRO_STORAGE_KEY) === "true";

      if (alreadyPlayed || shouldReduceMotion === true) {
        setIntroDone(true);
      }
    } catch {
      // If sessionStorage is unavailable, play the intro normally.
    }
  }, [shouldReduceMotion]);

  const revealWebsite = () => {
    setIntroDone(true);
  };

  const finishIntro = () => {
    setIntroDone(true);

    try {
      sessionStorage.setItem(INTRO_STORAGE_KEY, "true");
    } catch {
      // The intro can still finish without sessionStorage.
    }
  };

  return (
    <div className="relative min-h-screen bg-background font-sans text-foreground">
      <main
        inert={!introDone}
        aria-hidden={!introDone}
        className={`w-full bg-background transition-opacity duration-700 ${
          introDone ? "opacity-100" : "opacity-0"
        }`}
      >
        <Navbar />

        <HeroSection />

        <SectionReveal>
          <FeaturesSection />
        </SectionReveal>

        <SectionReveal delay={0.04}>
          <HowItWorksSection />
        </SectionReveal>

        <SectionReveal delay={0.04}>
          <AnalysisTypesSection />
        </SectionReveal>

        <SectionReveal delay={0.04}>
          <TechnologySection />
        </SectionReveal>

        <SectionReveal delay={0.04}>
          <ResultsSection />
        </SectionReveal>

        <SectionReveal delay={0.04}>
          <CtaSection />
        </SectionReveal>

        <Footer />
      </main>

      {mounted && !introDone && (
        <CinematicIntro
          reduceMotion={shouldReduceMotion}
          onReveal={revealWebsite}
          onDone={finishIntro}
        />
      )}
    </div>
  );
}
