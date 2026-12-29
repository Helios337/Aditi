export type Mood = "happy" | "sure" | "thinking" | "oops" | "proud";

const BROWS: Record<Mood, [string, string]> = {
  happy: ["M80 86 Q93 79 106 85", "M134 85 Q147 79 160 86"],
  sure: ["M80 88 Q93 82 106 88", "M134 80 Q147 72 160 79"],
  thinking: ["M80 82 Q93 78 106 86", "M134 86 Q147 78 160 82"],
  oops: ["M80 80 Q92 70 106 74", "M134 74 Q148 70 160 80"],
  proud: ["M80 82 Q93 73 106 81", "M134 81 Q147 73 160 82"],
};

function Mouth({ mood }: { mood: Mood }) {
  const line = { fill: "none", stroke: "#5c2417", strokeWidth: 4, strokeLinecap: "round" as const };
  if (mood === "oops") return <ellipse cx="120" cy="147" rx="8" ry="9.5" fill="#5c2417" />;
  if (mood === "thinking") return <path d="M111 146 Q120 142 130 147" {...line} />;
  if (mood === "sure") return <path d="M107 142 Q122 153 135 139" {...line} />;
  return (
    <>
      <path d="M102 138 Q120 142 138 138 Q135 158 120 158 Q105 158 102 138Z" fill="#5c2417" />
      <path d="M105 139.5 Q120 143 135 139.5 L134 145 Q120 148 106 145Z" fill="#fff" />
    </>
  );
}

function Braid({ side }: { side: 1 | -1 }) {
  return (
    <g transform={side === 1 ? undefined : "translate(240 0) scale(-1 1)"}>
      <g className="aditi-braid">
        {[0, 1, 2, 3].map((n) => (
          <ellipse key={n} cx={52 - n * 4} cy={136 + n * 21} rx={15 - n * 1.6} ry="13" fill={n % 2 ? "#2b1d3a" : "#1d1430"} />
        ))}
        <path d="M37 210 L18 200 Q14 212 20 221Z M37 210 L56 200 Q60 212 54 221Z" fill="#ff5d5d" />
        <circle cx="37" cy="210" r="6" fill="#cf1b33" />
        <path d="M30 217 Q37 240 44 217Z" fill="#1d1430" />
      </g>
    </g>
  );
}

/** Aditi as a group, so she can also stand inside a larger drawing. Box: 240 by 260. */
export function AditiFigure({ mood = "happy", look = [0, 0] }: { mood?: Mood; look?: [number, number] }) {
  const tilt = mood === "thinking" ? -5 : mood === "sure" ? 4 : 0;
  return (
    <g>
      <path d="M34 262 C36 212 78 190 120 190 C162 190 204 212 206 262Z" fill="#fff" />
      <path d="M62 262 C62 222 82 202 95 196 L120 230 L145 196 C158 202 178 222 178 262Z" fill="#ff5d5d" />
      <path d="M120 230 L145 196 C158 202 178 222 178 262 L120 262Z" fill="#e8464c" />
      <g className="aditi-head" style={{ transform: `rotate(${tilt}deg)` }}>
        <ellipse cx="120" cy="100" rx="74" ry="70" fill="#1d1430" />
        <Braid side={1} />
        <Braid side={-1} />
        <path d="M103 150 H137 V190 Q120 206 103 190Z" fill="#9a5b38" />
        <circle cx="59" cy="114" r="11" fill="#b06d44" />
        <circle cx="181" cy="114" r="11" fill="#a3623c" />
        <circle cx="58" cy="127" r="4" fill="#ffc21f" />
        <circle cx="182" cy="127" r="4" fill="#ffc21f" />
        <path d="M60 106 C60 66 86 50 120 50 C154 50 180 66 180 106 C180 146 152 170 120 170 C88 170 60 146 60 106Z" fill="#c17d52" />
        <path d="M150 58 C170 68 180 84 180 106 C180 146 152 170 120 170 C160 160 168 110 150 58Z" fill="#b06d44" />
        <path d="M55 104 C52 54 84 32 120 32 C156 32 188 54 185 104 C176 84 150 78 124 48 C98 78 66 84 55 104Z" fill="#1d1430" />
        <path d="M84 48 Q102 38 119 40" fill="none" stroke="#4a3560" strokeWidth="5" strokeLinecap="round" />
        <circle cx="80" cy="136" r="9" fill="#e07a5f" opacity="0.55" />
        <circle cx="160" cy="136" r="9" fill="#e07a5f" opacity="0.55" />
        <circle cx="93" cy="111" r="20" fill="#fff" />
        <circle cx="147" cy="111" r="20" fill="#fff" />
        <g className="aditi-pupils" data-pupils="" style={{ transform: `translate(${look[0]}px, ${look[1]}px)` }}>
          <circle cx="93" cy="111" r="9.5" fill="#1d1430" />
          <circle cx="147" cy="111" r="9.5" fill="#1d1430" />
          <circle cx="96" cy="107" r="3" fill="#fff" />
          <circle cx="150" cy="107" r="3" fill="#fff" />
        </g>
        <path className="aditi-lids" d="M73 111 A20 20 0 0 1 113 111 A20 20 0 0 1 73 111Z M127 111 A20 20 0 0 1 167 111 A20 20 0 0 1 127 111Z" fill="#b06d44" />
        <g fill="none" stroke="#14183d" strokeWidth="4.5">
          <circle cx="93" cy="111" r="20" />
          <circle cx="147" cy="111" r="20" />
          <path d="M113 109 Q120 104 127 109" />
        </g>
        <g fill="none" stroke="#1d1430" strokeWidth="5" strokeLinecap="round">
          <path d={BROWS[mood][0]} />
          <path d={BROWS[mood][1]} />
        </g>
        <path d="M117 127 Q121 132 125 127" fill="none" stroke="#8f5231" strokeWidth="3.5" strokeLinecap="round" />
        <Mouth mood={mood} />
      </g>
    </g>
  );
}

export function Aditi({ mood, look, className }: { mood?: Mood; look?: [number, number]; className?: string }) {
  return (
    <svg viewBox="0 24 240 236" className={className} aria-hidden="true">
      <AditiFigure mood={mood} look={look} />
    </svg>
  );
}
