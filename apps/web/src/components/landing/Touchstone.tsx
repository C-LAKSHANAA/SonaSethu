"use client";

/**
 * The hero: a kasauti (touchstone). A goldsmith rubs gold on this dark stone and reads the streak.
 * Here two streaks, the shop's and the karigar's, are drawn without seeing each other, then matched.
 * One orchestrated moment on load; nothing else on the page moves.
 */
export function Touchstone({ copy }: { copy: { shop: string; karigar: string; matched: string; weight: string; signed: string; label: string } }) {
  return (
    <figure className="relative mx-auto w-full max-w-[30rem]" data-tour="landing-touchstone">
      <div className="relative overflow-hidden rounded-[2rem] border border-sona-400/25 bg-kasauti-800 p-7 shadow-[0_28px_56px_-26px_rgba(44,32,24,0.65)] sm:p-9">
        {/* stone grain */}
        <svg className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.18] mix-blend-screen" aria-hidden="true">
          <filter id="grain">
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch" />
            <feColorMatrix values="0 0 0 0 0.78  0 0 0 0 0.68  0 0 0 0 0.56  0 0 0 0.5 0" />
          </filter>
          <rect width="100%" height="100%" filter="url(#grain)" />
        </svg>
        <div className="relative flex flex-col gap-7">
          {[copy.shop, copy.karigar].map((label, i) => (
            <div key={label}>
              <p className="text-[15px] font-medium text-paper-sand/85">{label}</p>
              <div className="mt-2 h-5 w-full">
                <svg viewBox="0 0 400 20" preserveAspectRatio="none" className="h-full w-full origin-left animate-streak" style={{ animationDelay: `${250 + i * 650}ms` }} aria-hidden="true">
                  <defs>
                    <linearGradient id={`s${i}`} x1="0" x2="1">
                      <stop offset="0" stopColor="#FAF5EC" stopOpacity="0.95" />
                      <stop offset="0.55" stopColor="#E4D0B1" />
                      <stop offset="1" stopColor="#A88B6A" stopOpacity="0.4" />
                    </linearGradient>
                  </defs>
                  <path d={i === 0 ? "M2 11 C 90 4, 180 15, 300 8 S 380 12, 398 9" : "M2 10 C 110 15, 200 5, 310 11 S 385 8, 398 10"} stroke={`url(#s${i})`} strokeWidth="9" strokeLinecap="round" fill="none" />
                </svg>
              </div>
            </div>
          ))}
          <div className="flex items-center gap-4 rounded-2xl border border-sona-300/30 bg-kasauti-900/70 px-5 py-4 animate-settle" style={{ animationDelay: "1650ms" }}>
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-sona-200 text-kasauti-900">
              <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12.5l4.5 4.5L19 7.5" />
              </svg>
            </span>
            <div>
              <p className="font-display text-2xl leading-none text-sona-100">{copy.matched}</p>
              <p className="mt-1.5 text-paper-sand/90">
                <span className="font-semibold tabular-nums text-paper-card">{copy.weight}</span>
                <span className="mx-2 text-paper-sand/40">/</span>
                {copy.signed}
              </p>
            </div>
          </div>
        </div>
      </div>
      <figcaption className="mt-3 px-2 text-center text-sm text-kasauti-600">{copy.label}</figcaption>
    </figure>
  );
}
