export function Intake() {
  return (
    <svg
      className="intake"
      viewBox="0 0 270 194"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinejoin="round"
    >
      <path d="m8 120 134-68 122 61-133 68Z" strokeDasharray="4 5" opacity=".45" />
      <path d="M20 52 96 14l36 18v16l92 46v44l-76 38-128-64Z" fill="var(--sunken)" />
      <path d="m20 52 76-38 36 18-76 38Z" fill="var(--surface)" />
      {[0, 1, 2].map((i) => (
        <g key={i} transform={`translate(${i * 17 + 20} ${-i * 8 + 24})`}>
          <path d="M25 0 142 58v85L25 85Z" fill="var(--surface)" />
          <path d="m38 21 86 43m-86-31 63 32m-63-20 54 27" stroke="var(--accent-text)" strokeWidth="4" />
        </g>
      ))}
      <path d="m20 52 36 18 10 18 82 41 18-16 76-38-18 63-76 38-128-64Z" fill="var(--emerald-tile)" />
      <path d="m20 52 36 18 10 18 82 41v47L20 112Z" fill="var(--accent)" />
      <path d="m148 129 94-54M40 93l32 16" stroke="#F2F0EA" strokeWidth="3" />
    </svg>
  );
}
