import { useId } from "react";
import styles from "./HeroStage.module.css";

// The paper, platen and scan head share a projection so their edges stay aligned.
const deck = "matrix(1 .35 -1 .52 250 90)";
const front = "matrix(1 .35 0 1 72 182.56)";
const exit = "matrix(1 -.52 0 1 448 159.3)";

export function AuditIllustration() {
  const hatch = useId();
  const shade = `url(#${hatch})`;
  return (
    <svg className={styles.art} viewBox="0 0 580 326" fill="none" aria-hidden="true"
      stroke="var(--ink)" strokeWidth="2.4" strokeLinejoin="round">
      <defs>
        <pattern id={hatch} width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">
          <path d="M0 0V5" strokeWidth="1.6" />
        </pattern>
      </defs>

      {/* Cast shadow and the two visible edges of the scanner bed. */}
      <g transform={deck}>
        <path transform="translate(55 49)" d="M0 0H207L237 54v122H0Z" fill={shade} stroke="none" opacity=".48" />
      </g>
      <g transform={front}>
        <path d="M6 28h188v15H6z" fill="var(--ink)" />
        <rect width="198" height="34" fill="var(--paper)" />
        <path d="M0 8h198" />
        {Array.from({length: 8}, (_, i) => <path key={i} d={`M${12+i*5} 14v13`} />)}
        <rect x="142" y="16" width="42" height="9" rx="2" fill="var(--ink)" />
        <path d="M148 20h13" stroke="var(--emerald-tile)" strokeWidth="4" />
      </g>
      <g transform={exit}>
        <path d="M-174 32h170v11h-170Z" fill="var(--ink)" />
        <path d="M-178 0H0v34h-178Z" fill="var(--paper)" />
        <path d="M-178 8H0v26h-178Z" fill={shade} />
      </g>
      <g transform={deck}>
        <rect width="198" height="178" fill="var(--paper)" />
        <rect x="6" y="11" width="184" height="156" fill="var(--ink)" />
        <path d="M6 20h184M6 158h184" stroke="var(--paper)" />
        <path d="M52 0h82v19H52Z" fill="var(--ink)" />
      </g>

      {/* Source listing entering from the left. */}
      <g transform="translate(0 -6)">
        <g transform={deck}>
          <path d="M-88 22H110v134H-88Z" fill="var(--paper)" />
          <path d="M-85 44H48" strokeWidth="1.5" />
          {[-77,-60,-43,-26,-9,8,25,42].map((x, i) => (
            <g key={x} transform={`translate(${x} 0)`} strokeWidth="5">
              <path d="M0 33v7" stroke="var(--ink)" />
              <path d={`M0 ${48 + (i%3)*10}v${[30,16,39,22][i%4]}`} stroke="var(--accent)" />
              <path d={`M0 ${[88,81,114,77][i%4]}V${[133,109,136,120][i%4]}`} />
            </g>
          ))}
        </g>
      </g>

      {/* Sheet emerging from the slot, bending over the edge of the bed. */}
      <path d="M354 141l73 26c50 18 42 40 90 57l42 15-134 70-42-15c-48-17-40-39-90-57l-73-26Z"
        fill="var(--paper)" />
      <path d="M220 211l73 26c50 18 42 40 90 57l42 15v-7l-42-15c-48-17-40-39-90-57l-73-26Z" fill={shade} />
      <path d="M354 134l73 26c50 18 42 40 90 57l42 15-134 70-42-15c-48-17-40-39-90-57l-73-26Z"
        fill="var(--paper)" />
      <g strokeWidth="5">
        <path d="M400 165l-97 50m112-45-59 31m73-25-98 51" />
        <path d="M445 186l-63 33m78-22-98 51" stroke="var(--accent)" />
      </g>
      <g transform="matrix(1 .35 -1 .52 474 211)">
        <circle cx="32" cy="31" r="24" fill="var(--accent)" />
        <path d="M17 32l17 11 6-28" stroke="var(--paper)" strokeWidth="6" />
        <path d="M10 71v31m15-31v51m15-51v39m15-39v24" strokeWidth="5" />
      </g>

      {/* Optical window, housing and recessed controls. */}
      <path d="M364 48v101l-18 9V58Z" fill="var(--ink)" />
      <path d="M223 211l137-71v-45l-137 71Z" fill="var(--emerald-tile)" opacity=".25" stroke="none" />
      <path d="M222 204l140-73" stroke="var(--emerald-tile)" strokeWidth="5" />
      <g transform="matrix(1 -.52 0 1 384 137)">
        <path d="M-178 0V-80L-168-90H-10L0-80V0h-18v-43h-142V0Z" fill="var(--accent)" />
        <path d="M-160 0v-43h142v9h-134V0Z" fill="var(--ink)" />
        <path d="M-153-38h126" stroke="var(--emerald-tile)" strokeWidth="4" />
        <path d="M-169-61H-9" stroke="var(--ink)" />
        <path d="M-166-72h28" stroke="var(--paper)" strokeWidth="4" />
        <circle cx="-15" cy="-72" r="4" fill="var(--paper)" />
      </g>
      <path d="M124 120.76 134 105.56 292 23.4 374 52.1 384 57 206 149.56Z" fill="var(--accent)" />
      <g transform="translate(0 -90)">
        <g transform={deck}>
          <path d="M52 10h82v158H52Z" fill="var(--emerald-tile)" />
          <path d="M65 23h56v130H65Z" fill="var(--accent)" />
          <path d="M69 149V27h48" stroke="var(--ink)" />
          <path d="M80 38v66m10-66v66m10-66v66" strokeWidth="4" />
          <rect x="78" y="116" width="28" height="22" rx="4" fill="var(--paper)" />
        </g>
      </g>
      <g transform={front}>
        <path d="M52 0v-80h82V0Z" fill="var(--paper)" />
        <path d="M52-80l10-18.7h82L134-80Z" fill="var(--paper)" />
        <path d="M52-80h82v21H52Z" fill="var(--accent)" />
        <path d="M61-69h20" stroke="var(--paper)" strokeWidth="4" />
        <circle cx="122" cy="-69" r="3" fill="var(--paper)" />
        <path d="M62-48h62v37H62Z" fill="var(--ink)" />
        {Array.from({length: 9}, (_, i) => (
          <path key={i} d={`M${69 + i*6} -42v24`} stroke="var(--paper)" strokeWidth="1.7" />
        ))}
      </g>
    </svg>
  );
}
