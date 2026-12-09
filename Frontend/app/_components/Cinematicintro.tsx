
"use client";

import { ScanLine } from "lucide-react";
import { useEffect, useRef, useSyncExternalStore } from "react";

const BRAND_NAME = "WellnessVision";

const MARK_AT_MS = 60;
const MARK_DURATION_MS = 760;
const BRAND_REVEAL_AT_MS = 430;
const LETTER_STAGGER_MS = 50;
const LETTER_DURATION_MS = 720;
const LOCKUP_DURATION_MS = 1000;
const TAGLINE_AT_MS = 1150;
const EXIT_AT_MS = 2000;
const CONTENT_EXIT_DURATION_MS = 500;

let introPlayed = false;
const introListeners = new Set<() => void>();

function readIntroPlayed(): boolean {
  return introPlayed;
}

function subscribeToIntro(onStoreChange: () => void): () => void {
  introListeners.add(onStoreChange);

  return () => {
    introListeners.delete(onStoreChange);
  };
}

function getIntroSnapshot(): boolean {
  return readIntroPlayed();
}

function getIntroServerSnapshot(): boolean {
  return false;
}

function notifyIntroListeners(): void {
  introListeners.forEach((listener) => listener());
}

export function hasPlayedIntro(): boolean {
  return readIntroPlayed();
}

export function markIntroPlayed(): void {
  if (introPlayed) return;

  introPlayed = true;
  notifyIntroListeners();
}

export function useHasPlayedIntro(): boolean {
  return useSyncExternalStore(
    subscribeToIntro,
    getIntroSnapshot,
    getIntroServerSnapshot
  );
}

type CinematicIntroProps = {
  reduceMotion: boolean | null;
  onReveal: () => void;
  onDone: () => void;
};

export default function CinematicIntro({
  reduceMotion,
  onReveal,
  onDone,
}: CinematicIntroProps) {
  const onRevealRef = useRef(onReveal);
  const onDoneRef = useRef(onDone);
  const contentRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    onRevealRef.current = onReveal;
  }, [onReveal]);

  useEffect(() => {
    onDoneRef.current = onDone;
  }, [onDone]);

  useEffect(() => {
    let finished = false;
    let revealed = false;

    let revealTimer: number | undefined;
    let finishTimer: number | undefined;

    const revealWebsite = () => {
      if (revealed) return;

      revealed = true;
      onRevealRef.current();
    };

    const finishIntro = () => {
      if (finished) return;

      finished = true;

      if (revealTimer !== undefined) {
        window.clearTimeout(revealTimer);
      }

      if (finishTimer !== undefined) {
        window.clearTimeout(finishTimer);
      }

      revealWebsite();

      // Reveal the Home even if the callback has an issue.
      markIntroPlayed();

      onDoneRef.current();
    };

    if (reduceMotion === true) {
      finishIntro();
      return;
    }

    revealTimer = window.setTimeout(() => {
      revealWebsite();
    }, EXIT_AT_MS);

    finishTimer = window.setTimeout(() => {
      finishIntro();
    }, EXIT_AT_MS + CONTENT_EXIT_DURATION_MS + 300);

    const contentElement = contentRef.current;

    const handleContentAnimationEnd = (event: AnimationEvent) => {
      if (
        event.target === contentElement &&
        event.animationName === "content-exit"
      ) {
        finishIntro();
      }
    };

    contentElement?.addEventListener(
      "animationend",
      handleContentAnimationEnd
    );

    return () => {
      if (revealTimer !== undefined) {
        window.clearTimeout(revealTimer);
      }

      if (finishTimer !== undefined) {
        window.clearTimeout(finishTimer);
      }

      contentElement?.removeEventListener(
        "animationend",
        handleContentAnimationEnd
      );
    };
  }, [reduceMotion]);

  const brandLetters = BRAND_NAME.split("");

  return (
    <div
      className="cinematic-intro"
      role="dialog"
      aria-modal="true"
      aria-label="WellnessVision introduction"
    >
      <div className="cinematic-content" ref={contentRef}>
        <div className="brand-row">
          <div className="brand-mark">
            <ScanLine className="brand-icon" />
          </div>

          <div className="word-row" aria-label={BRAND_NAME}>
            {brandLetters.map((letter, index) => (
              <span
                key={`${letter}-${index}`}
                className="brand-letter"
                style={{
                  animationDelay: `${
                    BRAND_REVEAL_AT_MS + index * LETTER_STAGGER_MS
                  }ms`,
                }}
                aria-hidden="true"
              >
                {letter}
              </span>
            ))}
          </div>
        </div>

        <p className="brand-tagline">
          AI-powered visual web &amp; posture analysis
        </p>
      </div>

      <style
        dangerouslySetInnerHTML={{
          __html: `
            .cinematic-intro {
              position: fixed;
              inset: 0;
              z-index: 9999;
              display: flex;
              align-items: center;
              justify-content: center;
              pointer-events: auto;
              overflow: hidden;
              background:transparent;
            }

            .cinematic-content {
              display: flex;
              flex-direction: column;
              align-items: center;
              padding: 0 24px;
              animation: content-exit ${CONTENT_EXIT_DURATION_MS}ms
                cubic-bezier(0.76, 0, 0.24, 1)
                ${EXIT_AT_MS}ms forwards;
              will-change: opacity, transform;
            }

            .brand-row {
              --brand-size: clamp(24px, 5.4vw, 56px);

              display: flex;
              align-items: center;
              gap: 18px;
              transform: translateX(calc(var(--brand-size) * 1.6));
              animation: lockup-settle ${LOCKUP_DURATION_MS}ms
                cubic-bezier(0.16, 1, 0.3, 1)
                ${BRAND_REVEAL_AT_MS}ms forwards;
            }

            .brand-mark {
              width: calc(var(--brand-size) * 0.82);
              height: calc(var(--brand-size) * 0.82);
              flex-shrink: 0;
              display: flex;
              align-items: center;
              justify-content: center;
              border: 1px solid
                color-mix(in srgb, var(--primary, #6366f1) 33%, transparent);
              border-radius: calc(var(--brand-size) * 0.2132);
              background: var(--primary, #6366f1);
              opacity: 0;
              transform: scale(0.9);
              animation: mark-enter ${MARK_DURATION_MS}ms
                cubic-bezier(0.16, 1, 0.3, 1)
                ${MARK_AT_MS}ms forwards;
            }

            .brand-icon {
              width: 48%;
              height: 48%;
              color: var(--primary-foreground, #fff);
              stroke-width: 2;
            }

            .word-row {
              display: flex;
              align-items: center;
              white-space: nowrap;
            }

            .brand-letter {
              color: var(--foreground, #fff);
              font-size: var(--brand-size);
              font-weight: 800;
              line-height: 1.02;
              letter-spacing: -0.045em;
              opacity: 0;
              transform: translateX(calc(var(--brand-size) * -0.18));
              animation: letter-enter ${LETTER_DURATION_MS}ms
                cubic-bezier(0.16, 1, 0.3, 1) forwards;
            }

            .brand-tagline {
              margin-top: 22px;
              color: var(--muted-foreground, #a1a1aa);
              font-size: 10.5px;
              font-weight: 500;
              letter-spacing: 3.2px;
              line-height: 1.5;
              text-align: center;
              text-transform: uppercase;
              opacity: 0;
              transform: translateY(10px);
              animation: tagline-enter 650ms
                cubic-bezier(0.16, 1, 0.3, 1)
                ${TAGLINE_AT_MS}ms forwards;
            }

            @keyframes mark-enter {
              to {
                opacity: 1;
                transform: scale(1);
              }
            }

            @keyframes letter-enter {
              to {
                opacity: 1;
                transform: translateX(0);
              }
            }

            @keyframes lockup-settle {
              to {
                transform: translateX(0);
              }
            }

            @keyframes tagline-enter {
              to {
                opacity: 1;
                transform: translateY(0);
              }
            }

            @keyframes content-exit {
              to {
                opacity: 0;
                transform: translateY(-22px);
              }
            }

            @media (max-width: 480px) {
              .brand-row {
                --brand-size: clamp(21px, 6vw, 30px);
                gap: 10px;
              }

              .brand-tagline {
                max-width: 280px;
                font-size: 9px;
                letter-spacing: 2px;
              }
            }

            @media (prefers-reduced-motion: reduce) {
              .cinematic-content,
              .brand-mark,
              .brand-letter,
              .brand-row,
              .brand-tagline {
                animation: none !important;
                opacity: 1;
                transform: none;
              }
            }
          `,
        }}
      />
    </div>
  );
}
