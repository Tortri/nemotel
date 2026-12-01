import * as React from "react";

export type NemoTheme = "dark" | "light";

const THEME = {
  dark: { ink: "#e9e9ed", halo: "#161826", dot: "#9184d9", tileBg: "#1a1d30", tileBorder: "#3a3e5e", tileDot: "#a597ee" },
  light: { ink: "#161826", halo: "#eceaf2", dot: "#6a5bc4", tileBg: "#eceaf2", tileBorder: "#c9c6d8", tileDot: "#6a5bc4" },
} as const;

type Base = Omit<React.SVGProps<SVGSVGElement>, "viewBox" | "children"> & {
  /** "dark" = for dark backgrounds, "light" = for light backgrounds */
  theme?: NemoTheme;
  /** Width in px; height follows the aspect ratio. */
  size?: number;
};

const dim = (size: number | undefined, ratio: number, fallback: number) => {
  const w = size ?? fallback;
  return { width: w, height: w / ratio };
};

const WORD_PATHS = (
  <>
    <path d="M10 75V5L50 75V5" />
    <path d="M135 5H95V75H135M95 40H128" />
    <path d="M180 75V5L200 48L220 5V75" />
    <circle cx="295" cy="40" r="35" />
  </>
);

function WordInner({ c }: { c: (typeof THEME)[NemoTheme] }) {
  return (
    <>
      <g fill="none" stroke={c.ink} strokeWidth={10} strokeLinejoin="round" strokeLinecap="round">
        {WORD_PATHS}
      </g>
      <circle cx={320} cy={15} r={11} fill={c.dot} stroke={c.halo} strokeWidth={5} />
    </>
  );
}

/** NEMO wordmark; the O carries the orbiting UE dot. */
export function NemoWordmark({ theme = "dark", size, ...p }: Base) {
  const c = THEME[theme];
  return (
    <svg viewBox="-10 -10 360 100" role="img" aria-label="NEMO" {...dim(size, 3.6, 260)} {...p}>
      <WordInner c={c} />
    </svg>
  );
}

/** Wordmark with NEMOTEL beneath (live text: loads Inter via your app CSS). */
export function NemotelLockup({ theme = "dark", size, ...p }: Base) {
  const c = THEME[theme];
  return (
    <svg viewBox="0 0 360 160" role="img" aria-label="NEMOTEL" {...dim(size, 2.25, 260)} {...p}>
      <svg x={0} y={0} width={360} height={100} viewBox="-10 -10 360 100">
        <WordInner c={c} />
      </svg>
      <text
        x={180} y={146} textAnchor="middle" fill={c.ink}
        fontFamily='Inter, system-ui, sans-serif' fontWeight={500} fontSize={18} letterSpacing={9.9}
      >
        NEMOTEL
      </text>
    </svg>
  );
}

/** Ring + satellite only. For favicons and avatars. */
export function NemoSymbol({ theme = "dark", size = 72, ...p }: Base) {
  const c = THEME[theme];
  return (
    <svg viewBox="0 0 100 100" role="img" aria-label="NEMO" width={size} height={size} {...p}>
      <circle cx={50} cy={50} r={33} fill="none" stroke={c.ink} strokeWidth={11} />
      <circle cx={73.5} cy={26.5} r={12} fill={c.dot} stroke={c.halo} strokeWidth={5} />
    </svg>
  );
}

/** App icon tile. Uses the reinforced stroke automatically at <= 32px. */
export function NemoAppIcon({ theme = "dark", size = 120, ...p }: Base) {
  const c = THEME[theme];
  const small = size <= 32;
  const r = small ? 30 : 31;
  const sw = small ? 17 : 13;
  const dr = small ? 16 : 13.5;
  const o = r * Math.SQRT1_2;
  return (
    <svg viewBox="0 0 120 120" role="img" aria-label="NEMO" width={size} height={size} {...p}>
      <rect width={120} height={120} rx={27} fill={c.tileBg} />
      <rect x={0.75} y={0.75} width={118.5} height={118.5} rx={26.5} fill="none" stroke={c.tileBorder} strokeWidth={1.5} />
      <circle cx={60} cy={60} r={r} fill="none" stroke={c.ink} strokeWidth={sw} />
      <circle cx={60 + o} cy={60 - o} r={dr} fill={c.tileDot} stroke={c.tileBg} strokeWidth={5} />
    </svg>
  );
}
