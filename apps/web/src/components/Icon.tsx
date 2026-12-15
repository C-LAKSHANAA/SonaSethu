/** Small line icons drawn for SonaSetu (24px grid, 1.75 stroke). Decorative: always paired with a text label. */

const PATHS = {
  jobs: "M4 6.5h16M4 12h16M4 17.5h10",
  plus: "M12 5v14M5 12h14",
  sign: "M4 18c3-1 4.5-6 7-6s1.5 4 4 4 3-3 5-3M4 21h16",
  scale: "M12 3v15M5 7h14M5 7l-3 7a3 3 0 0 0 6 0L5 7Zm14 0-3 7a3 3 0 0 0 6 0l-3-7ZM8 21h8",
  people: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Zm-6 9c0-3.3 2.7-6 6-6s6 2.7 6 6m1.5-9.5a3 3 0 1 0-1-5.8M18 14c2 .6 3.5 2.6 3.5 5",
  khata: "M6 3h11a2 2 0 0 1 2 2v16l-3-2-3 2-3-2-3 2V5a2 2 0 0 1 2-2Zm3 5h6M9 12h6",
  load: "M4 20V10m5.3 10V4m5.4 16v-7M20 20V8",
  passport: "M7 3h10a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm5 10a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-4 4h8",
  agent: "M12 3v3M7 8h10a3 3 0 0 1 3 3v5a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3v-5a3 3 0 0 1 3-3Zm2 5v1m6-1v1",
  settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm7.4-3a7.4 7.4 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7.3 7.3 0 0 0-2-1.2L14.5 3h-5l-.4 2.6a7.3 7.3 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6a7.4 7.4 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-1c.6.5 1.3.9 2 1.2l.4 2.6h5l.4-2.6c.7-.3 1.4-.7 2-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2Z",
  check: "M5 12.5l4.5 4.5L19 7.5",
  back: "M15 5l-7 7 7 7",
  arrowRight: "M9 5l7 7-7 7",
  logout: "M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 16l4-4-4-4M14 12H4",
  record: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Zm-7 9a7 7 0 0 0 14 0M12 19v3",
  compass: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Zm3.5-13.5-2.2 5.2-5.3 2.3 2.2-5.2 5.3-2.3Z",
  close: "M6 6l12 12M18 6 6 18",
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name, className = "h-5 w-5" }: { name: IconName; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

/** The SonaSetu mark: a bridge whose arch is a warm gold streak on an espresso touchstone. */
export function Mark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden="true">
      <rect x="1" y="1" width="38" height="38" rx="11" fill="#3F3026" />
      <path d="M8 27c3.5-9 20.5-9 24 0" stroke="#E4D0B1" strokeWidth="3.2" fill="none" strokeLinecap="round" />
      <path d="M8 27h24" stroke="#8B7055" strokeWidth="3.2" strokeLinecap="round" />
      <circle cx="20" cy="15.5" r="2.2" fill="#FAF5EC" />
    </svg>
  );
}
