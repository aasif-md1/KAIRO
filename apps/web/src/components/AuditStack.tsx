import { useId } from "react";

const ticks = Array.from({ length: 21 }, (_, i) => i);
const layers = ["Source", "Analysis", "Evidence"];

// One oblique coordinate system for the paper, scanner and processor.
export function AuditStack({ sample = 0, labels = layers }: { sample?: number; labels?: string[] }) {
  const id = useId();
  const file = ["orders.js:42", "payment.js:14", "db.js:88", "server.js:29"][sample];
  return (
    <svg className="stack" viewBox="0 0 660 458" fill="none" aria-hidden="true">
      <defs>
        <pattern id={id + "dots"} width="17" height="17" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="1" fill="currentColor" opacity=".16" />
        </pattern>
        <pattern id={id + "grain"} width="5" height="5" patternUnits="userSpaceOnUse">
          <path d="M0 0V5" stroke="currentColor" opacity=".4" />
        </pattern>
        <pattern id={id + "mesh"} width="22" height="22" patternUnits="userSpaceOnUse">
          <path d="M0 22V0H22" stroke="#4CC2A2" strokeWidth="1.4" />
        </pattern>
      </defs>
      <path fill={`url(#${id}dots)`} d="M8 12H655V446H8Z" />
      <g stroke="currentColor" strokeWidth="1" opacity=".28">
        <path d="M12 220 416 18M12 279 532 19M110 442 648 173M205 443 648 222M648 287 100 13M648 222 230 13M15 195 507 441M15 252 391 440" />
        <path strokeDasharray="4 5" d="M120 128V327M540 128V327M330 225V439M330 20V233" />
        {[20, 640].map((x) =>
          [23, 430].map((y) => <path key={x + y} d={`M${x - 7} ${y}h14m-7 -7v14`} />),
        )}
      </g>
      <path d="m105 329 225-112 225 112-225 113Z" fill={`url(#${id}grain)`} opacity=".45" />
      <g stroke="var(--text)" strokeLinejoin="round">
        <path d="m120 298 210-105 210 105v24L330 427 120 322Z" fill="#0B0D12" />
        <path d="M330 403v24l210-105v-24Z" fill="#333844" />
        <path d="m120 298 210-105 210 105-210 105Z" fill="#12151C" stroke="var(--line-strong)" />
        {ticks.map((i) => (
          <path
            key={i}
            d={`M${134 + i * 8} ${311 + i * 4}v9`}
            stroke={i < 4 ? "#4CC2A2" : "#575C69"}
            strokeWidth="3"
          />
        ))}
        <path d="m359 400 132-66m-132 72 132-66" stroke="#080A0E" strokeWidth="3" />
      </g>
      <g transform="matrix(1 .5 -1 .5 330 193)">
        {ticks.slice(0, 9).map((i) => (
          <path
            key={i}
            d={`M${42 + i * 15} 201v-25l${i * 2} -12V95 M201 ${42 + i * 15}h-30l-13 10H80`}
            stroke="#4CC2A2"
            opacity=".65"
          />
        ))}
        <rect x="46" y="46" width="118" height="118" fill="#0F2A23" stroke="#4CC2A2" strokeWidth="2" />
        <rect x="57" y="57" width="96" height="96" fill={`url(#${id}mesh)`} />
      </g>
      <g className="scan-plane">
        <path d="m120 220 210-105 210 105v10L330 335 120 230Z" fill="#0E6B57" stroke="#0A5545" />
        <path d="m120 220 210-105 210 105-210 105Z" fill="#0B9079" stroke="#4CC2A2" strokeWidth="2" />
        <g transform="matrix(1 .5 -1 .5 330 115)">
          <rect width="210" height="210" fill={`url(#${id}mesh)`} />
          <path
            d="M14 42V14H42M168 14H196V42M14 168V196H42M168 196H196V168"
            stroke="#F2F0EA"
            strokeWidth="3"
          />
          <circle cx="105" cy="105" r="76" stroke="#DDEDE7" strokeDasharray="2 5" strokeWidth="4" />
        </g>
      </g>
      <g className="paper-stack">
        {[22, 11, 0].map((d) => (
          <g
            key={d}
            transform={`translate(0 ${d})`}
            stroke="#0B0D12"
            strokeWidth="1.6"
            strokeLinejoin="round"
          >
            <path d="m120 128 210-105 210 105v5L330 238 120 133Z" fill="#CFCCC2" />
            <path d="m120 128 210-105 210 105-210 105Z" fill={d ? "#E9E6DE" : "#FAF9F5"} />
          </g>
        ))}
        <g transform="matrix(1 .5 -1 .5 330 23)">
          <path d="M0 34H210M34 34V210" stroke="#7A7667" />
          <path d="M12 12H24V24H12Z" fill="#0E6B57" />
          <text
            x="34"
            y="23"
            fill="#0B0D12"
            fontFamily="var(--font-mono)"
            fontWeight="bold"
            fontSize="16"
          >
            {file}
          </text>
          {[94, 65, 111, 69, 85, 106, 87, 52, 90].map((l, i) => (
            <g key={i} transform={`translate(0 ${51 + i * 17})`}>
              {i === sample + 3 && <rect x="35" y="-8" width="174" height="16" fill="#DDEDE7" />}
              <path
                d={`M12 0h10M${47 + (i % 3) * 10} 0h${l}`}
                stroke={i === sample + 3 ? "#0E6B57" : "#333844"}
                strokeWidth={i === sample + 3 ? 7 : 4}
              />
              <path d={`M${57 + (i % 3) * 10 + l} 0h19`} stroke="#0B9079" strokeWidth="4" />
            </g>
          ))}
        </g>
      </g>
      <g key={sample} stroke="var(--accent-text)" strokeWidth="2">
        <path
          className="trace"
          pathLength="1"
          d={`M${361 - sample * 17} ${141 + sample * 8.5}v119l64 32v58l47 24h150`}
        />
        <circle
          cx={361 - sample * 17}
          cy={141 + sample * 8.5}
          r="8"
          fill="#0E6B57"
          stroke="#FAF9F5"
          strokeWidth="3"
        />
        <circle cx="425" cy="292" r="5" fill="#DDEDE7" />
        <circle cx="425" cy="350" r="5" fill="#4CC2A2" />
      </g>
      <g fontSize="16" fontWeight="600" fontFamily="var(--font-mono)" fill="currentColor">
        <path d="M40 58H154L216 89M536 220l38-19h64" fill="none" stroke="currentColor" />
        <text x="40" y="49">
          {labels[0]}
        </text>
        <text x="638" y="191" textAnchor="end">
          {labels[1]}
        </text>
        <text x="620" y="365" textAnchor="end">
          {labels[2]}
        </text>
        <path d="M212 85h8v8h-8zM532 216h8v8h-8zM618 370h8v8h-8z" />
      </g>
    </svg>
  );
}
