import { Braces, FileCode2, FileSearch, KeyRound, Database, Globe, Route } from "lucide-react";

const checks = [Route, KeyRound, Database, Globe];

export function EvidencePath({ sample }: { sample: number }) {
  const Check = checks[sample];
  return (
    <svg className="evidence-path" viewBox="0 0 270 56" fill="none" aria-hidden="true">
      <g stroke="currentColor" opacity=".32" strokeWidth=".8">
        <path d="M5 28H63l13-13h34l13 13h27l13 13h34l13-13h55" />
        <path d="M8 33h48l14 14h27m76-38h27l14 14h48" />
        <circle cx="99" cy="47" r="2" />
        <circle cx="171" cy="9" r="2" />
      </g>
      <path
        className="evidence-draw"
        strokeWidth="2"
        stroke="currentColor"
        pathLength="1"
        d="M26 28h44l9-9h28l9 9h38l9 9h28l9-9h44"
      />
      {[FileCode2, Check, FileSearch].map((Icon, i) => (
        <g key={i} transform={`translate(${26 + i * 109},28)`}>
          <path
            d="M-17-17H10L17-10V17H-17Z"
            fill={i === 1 ? "var(--accent)" : "var(--surface)"}
            stroke="currentColor"
          />
          <Icon x={-9} y={-9} size={18} color={i === 1 ? "var(--on-accent)" : "currentColor"} />
        </g>
      ))}
    </svg>
  );
}

type Zone = "code" | "logic" | "sandbox" | "client" | "data";

export function ZoneDrawing({ type }: { type: Zone }) {
  return (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <g opacity=".45">
        <path d="M4 58h36l12 12h25M236 58h-36l-12 12h-25M12 48h40l9 9M228 48h-40l-9 9" />
        <circle cx="10" cy="48" r="2" />
        <circle cx="230" cy="48" r="2" />
        <path strokeDasharray="3 4" d="m47 58 73-36 73 36-73 36Z" />
      </g>
      <path d="m63 55 57-28 57 28v7L120 90 63 62Z" fill="var(--accent)" />
      <path d="m63 55 57 28 57-28-57-28Z" fill="var(--accent-tint)" />
      {type === "client" || type === "code" ? (
        <g>
          <path d="M85 10 91 7l66 31v39l-6 3-66-31Z" fill="var(--surface)" />
          <path d="m85 10 66 31v39m0-39 6-3m-72-18 66 31" />
          {type === "code" ? (
            <Braces x="0" y="0" size={22} transform="matrix(1 .47 0 1 108 34)" />
          ) : (
            <path d="m96 32 33 16m-33-8 22 11" strokeWidth="3" />
          )}
        </g>
      ) : type === "data" ? (
        [47, 31, 15].map((y) => (
          <g key={y} transform={`translate(120 ${y})`}>
            <path d="M-34 0v13c0 16 68 16 68 0V0" fill="var(--surface)" />
            <ellipse rx="34" ry="12" fill="var(--surface)" />
            <path d="M10 18l13-3" strokeWidth="3" />
          </g>
        ))
      ) : type === "logic" ? (
        <g transform="translate(120 17)">
          <path d="M0 0v17l-28 13v17m28-30 28 13v17M0 17v45" strokeWidth="3" />
          {[
            [0, 0],
            [-28, 47],
            [28, 47],
            [0, 62],
          ].map(([x, y]) => (
            <circle key={x + y} cx={x} cy={y} r="7" fill="var(--surface)" />
          ))}
        </g>
      ) : (
        <g>
          <path strokeDasharray="4 3" d="M78 25 120 4l42 21v32l-42 21-42-21Z" />
          <path d="M92 36 120 22l28 14v25l-28 14-28-14Z" fill="var(--surface)" />
          <path d="m92 36 28 14 28-14m-28 14v25" />
          <path d="m98 48 14 7m-14 0 14 7" strokeWidth="3" />
        </g>
      )}
    </g>
  );
}

export function ZoneArt({ type }: { type: Zone }) {
  return (
    <svg viewBox="0 0 240 98" className="zone-art" aria-hidden="true">
      <ZoneDrawing type={type} />
    </svg>
  );
}
