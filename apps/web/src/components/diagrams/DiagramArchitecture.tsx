const zones = [
  [
    "Client edge",
    "Next.js in your browser. Encrypted session cookie, TLS 1.3 and no telemetry.",
    "HTTPS",
  ],
  [
    "Control plane",
    "FastAPI and an isolated multi-tenant database store metadata. No long-term source storage.",
    "Queue",
  ],
  [
    "Execution sandbox",
    "Ephemeral gVisor worker. No database credentials or outbound internet access.",
    "",
  ],
];

function Boundary({ index }: { index: number }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 280 154" fill="none" stroke="currentColor" strokeWidth="1.45">
      <path d="m14 92 126-61 126 61-126 59Z" strokeDasharray="4 5" opacity=".5" />
      <path d="M0 92h68m144 0h68" stroke="var(--accent-text)" strokeWidth="2" />
      <path d="m56 90 84-40 84 40v10l-84 40-84-40Z" fill="#12151C" stroke="#A3A39F" />
      <path d="m56 90 84-40 84 40-84 40Z" fill="#0E6B57" stroke="#4CC2A2" />
      {index === 0 && (
        <g stroke="#0B0D12" fill="#FAF9F5">
          <path d="M89 20l9-5 100 44v59l-10 4-99-44Z" />
          <path d="m89 20 99 43v59M188 63l10-4M89 34l99 43" />
          <path d="m104 55 18 8m-18 1 51 23m-51-14 35 16" stroke="#0B9079" strokeWidth="4" />
        </g>
      )}
      {index === 1 &&
        [72, 49, 26].map((y) => (
          <g key={y} transform={`translate(0 ${y})`} stroke="#0B0D12">
            <path d="M81 0v22c0 28 118 28 118 0V0" fill="#E9E6DE" />
            <ellipse cx="140" rx="59" ry="21" fill="#FAF9F5" />
            <path d="m165 25 18-4" stroke="#0E6B57" strokeWidth="4" />
          </g>
        ))}
      {index === 2 && (
        <>
          <path
            d="M76 39 140 8l64 31v55l-64 31-64-31Z"
            fill="#DDEDE7"
            fillOpacity=".28"
            strokeDasharray="4 3"
          />
          <path d="m99 67 41-20 41 20v29l-41 20-41-20Z" fill="#12151C" stroke="#4CC2A2" />
          <path d="m99 67 41 20 41-20m-41 20v29M76 39l64 31 64-31" stroke="#4CC2A2" />
        </>
      )}
    </svg>
  );
}

export function DiagramArchitecture() {
  return (
    <ol className="zones">
      {zones.map(([name, description, link], index) => (
        <li key={name}>
          <Boundary index={index} />
          {link && <small>{link} →</small>}
          <h3>{name}</h3>
          <p>{description}</p>
        </li>
      ))}
    </ol>
  );
}
