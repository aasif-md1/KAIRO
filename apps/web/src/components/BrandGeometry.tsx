import React from "react";

interface BrandGeometryProps {
  className?: string;
  style?: React.CSSProperties;
}

export function BrandGeometry({ className, style }: BrandGeometryProps) {
  return (
    <div
      className={className}
      aria-hidden="true"
      style={{ position: "absolute", inset: 0, overflow: "hidden", pointerEvents: "none", ...style }}
    >
      <svg className="audit-backdrop" width="100%" height="100%" fill="none">
        <defs>
          <pattern id="audit-grid" width="18" height="18" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r=".9" fill="var(--line-strong)" opacity=".48" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#audit-grid)" />
      </svg>
      <svg className="board-tracks" viewBox="0 0 540 136" fill="none" stroke="var(--line-strong)">
        {[0, 1, 2, 3, 4].map((i) => (
          <g
            key={i}
            transform={`translate(0 ${i * 10})`}
            opacity={i === 2 ? 1 : 0.38}
            stroke={i === 2 ? "var(--accent-text)" : undefined}
          >
            <path
              d={`M540 4H409l-52 52H${201 - i * 13}l-26 26H${94 - i * 18}`}
              strokeWidth={i === 2 ? 1.8 : 1}
            />
            <circle cx={90 - i * 18} cy="82" r="3.5" />
          </g>
        ))}
      </svg>
    </div>
  );
}
