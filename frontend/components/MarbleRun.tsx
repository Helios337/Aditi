"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AditiFigure, type Mood } from "@/components/Aditi";

type Point = [number, number];
type Value = 0 | 5;

/** Each ruler carries one line of working. The marble rolls from `from` to `to`. */
const RULERS: { from: Point; to: Point; text: string; says: Record<Value, string>; chip: Point }[] = [
  { from: [40, 128], to: [440, 156], text: "2x² = 10x", says: { 0: "0 = 0", 5: "50 = 50" }, chip: [548, 92] },
  { from: [606, 246], to: [206, 274], text: "x² = 5x", says: { 0: "0 = 0", 5: "25 = 25" }, chip: [88, 238] },
  { from: [40, 372], to: [440, 400], text: "x = 5", says: { 0: "0 = 5", 5: "5 = 5" }, chip: [548, 352] },
];
const HALF = 22;
const R = 23;
const HEAD: Point = [240, 512];

const STORY: Record<Value, string> = {
  0: "x = 0 solves the first two lines, but not the last. Dividing both sides by x threw an answer away.",
  5: "x = 5 survives every line, so the work looks right. That is why this mistake is so easy to miss.",
};

const mix = (a: number, b: number, t: number) => a + (b - a) * t;

/** Where the centre of the marble sits when it is t of the way along a ruler. */
function onRuler(index: number, t: number): Point {
  const { from, to } = RULERS[index];
  return [mix(from[0], to[0], t), mix(from[1], to[1], t) - HALF - R];
}

interface Move {
  ms: number;
  at: (t: number) => Point;
  land?: () => void;
}

const fall = (from: Point, to: Point, ms: number, land?: () => void): Move => ({
  ms,
  at: (t) => [mix(from[0], to[0], t), mix(from[1], to[1], t * t)],
  land,
});

const hop = (from: Point, to: Point, height: number, ms: number, land?: () => void): Move => ({
  ms,
  at: (t) => [mix(from[0], to[0], t), mix(from[1], to[1], t) - height * 4 * t * (1 - t)],
  land,
});

const roll = (index: number, a: number, b: number, ms: number, land?: () => void): Move => ({
  ms,
  at: (t) => onRuler(index, mix(a, b, t ** 1.7)),
  land,
});

function Ruler({ index, broken, dip }: { index: number; broken: boolean; dip: number }) {
  const { from, to, text } = RULERS[index];
  const flip = to[0] < from[0];
  const [left, right] = flip ? [to, from] : [from, to];
  const length = Math.hypot(right[0] - left[0], right[1] - left[1]);
  // Rounded, because Node and browsers can differ in the last digit and React then reports a mismatch.
  const angle = ((Math.atan2(right[1] - left[1], right[0] - left[0]) * 180) / Math.PI).toFixed(3);
  const mid = length / 2;
  const edge = `L${mid + 5} -22 L${mid - 7} -9 L${mid + 6} 3 L${mid - 5} 13 L${mid + 2} 22`;
  const back = `L${mid + 2} 22 L${mid - 5} 13 L${mid + 6} 3 L${mid - 7} -9 L${mid + 5} -22`;
  const halves = [
    { id: "a", path: `M-14 -22 ${edge} L-14 22Z`, turn: 27, pivot: "0px 0px" },
    { id: "b", path: `M${length + 14} 22 ${back} L${length + 14} -22Z`, turn: -27, pivot: `${length}px 0px` },
  ];
  return (
    <g transform={`translate(${left[0]} ${left[1]}) rotate(${angle})`}>
      <g key={dip} className={dip ? "ruler-dip" : undefined}>
        {halves.map((half) => (
          <g
            key={half.id}
            className="half"
            style={{ transform: broken ? `rotate(${half.turn}deg)` : "rotate(0deg)", transformOrigin: half.pivot }}
          >
            <clipPath id={`ruler-${index}-${half.id}`}>
              <path d={half.path} />
            </clipPath>
            <g clipPath={`url(#ruler-${index}-${half.id})`}>
              <rect x="-14" y="-22" width={length + 28} height="44" rx="6" fill={broken ? "#ffe3e3" : "#ffffff"} />
              <rect x="-14" y="16" width={length + 28} height="6" fill={broken ? "#cf1b33" : "#cfd8f7"} />
              {Array.from({ length: 41 }, (_, n) => (
                <rect key={n} x={(length / 40) * n - 0.75} y="-22" width="1.5" height={n % 5 ? 6 : 11} fill="#14183d" opacity="0.5" />
              ))}
              <text
                x={mid}
                y="12"
                textAnchor="middle"
                fontSize="31"
                fontWeight="700"
                fill={broken ? "#cf1b33" : "#2636cf"}
                style={{ fontFamily: "var(--font-kalam)" }}
              >
                {text}
              </text>
            </g>
          </g>
        ))}
      </g>
    </g>
  );
}

/** The idea behind Aditi: put a true answer through every line, and see which line cannot hold it. */
export function MarbleRun() {
  const [value, setValue] = useState<Value>(0);
  const [reached, setReached] = useState(0);
  const [broken, setBroken] = useState(false);
  const [mood, setMood] = useState<Mood>("happy");
  const [story, setStory] = useState(false);
  const ball = useRef<SVGGElement>(null);
  const spin = useRef<SVGGElement>(null);
  const scene = useRef<SVGSVGElement>(null);
  const frame = useRef(0);

  const place = useCallback(([x, y]: Point, angle: number) => {
    ball.current?.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
    spin.current?.setAttribute("transform", `rotate(${angle.toFixed(1)})`);
    const eyes = scene.current?.querySelector<SVGGElement>("[data-pupils]");
    const [dx, dy] = [x - HEAD[0], y - (HEAD[1] + 80)];
    const far = Math.hypot(dx, dy) || 1;
    if (eyes) eyes.style.transform = `translate(${((dx / far) * 8).toFixed(1)}px, ${((dy / far) * 8).toFixed(1)}px)`;
  }, []);

  const drop = useCallback(
    (next: Value) => {
      cancelAnimationFrame(frame.current);
      setValue(next);
      setReached(0);
      setBroken(false);
      setStory(false);
      setMood("happy");

      const moves: Move[] = [];
      let last: Point = [92, -40];
      RULERS.forEach((_, index) => {
        const start = onRuler(index, 0.1);
        const next1 = onRuler(index, 0.2);
        moves.push(fall(last, start, index ? 330 : 420, () => setReached(index + 1)));
        moves.push(hop(start, next1, 16, 230));
        if (index === 2 && next === 0) {
          moves.push(
            roll(index, 0.2, 0.5, 620, () => {
              setBroken(true);
              setMood("oops");
            })
          );
          last = onRuler(index, 0.5);
        } else {
          moves.push(roll(index, 0.2, 1.03, 900));
          last = onRuler(index, 1.03);
        }
      });
      if (next === 0) {
        const floor: Point = [432, 700 - R];
        moves.push(fall(last, [HEAD[0] + 2, HEAD[1] - R + 6], 330));
        moves.push(hop([HEAD[0] + 2, HEAD[1] - R + 6], floor, 80, 640));
        moves.push(hop(floor, [462, 700 - R], 22, 300, () => setStory(true)));
      } else {
        moves.push(fall(last, [560, 640], 520, () => setMood("proud")));
        moves.push(hop([560, 640], [560, 640], 16, 260, () => setStory(true)));
      }

      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        moves.forEach((move) => move.land?.());
        place(moves[moves.length - 1].at(1), 0);
        return;
      }

      let current = 0;
      let began = performance.now();
      let turned = 0;
      let x = moves[0].at(0)[0];
      const tick = (now: number) => {
        let move = moves[current];
        while (now - began >= move.ms) {
          began += move.ms;
          move.land?.();
          current += 1;
          if (current === moves.length) {
            place(move.at(1), Math.round(turned / 360) * 360);
            return;
          }
          move = moves[current];
        }
        const point = move.at((now - began) / move.ms);
        turned += ((point[0] - x) / (Math.PI * 2 * R)) * 360;
        x = point[0];
        place(point, turned);
        frame.current = requestAnimationFrame(tick);
      };
      frame.current = requestAnimationFrame(tick);
    },
    [place]
  );

  useEffect(() => {
    // On a phone the run starts below the first screen, so wait until it is seen.
    let wait: ReturnType<typeof setTimeout> | undefined;
    const watcher = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        watcher.disconnect();
        wait = setTimeout(() => drop(0), 600);
      },
      { threshold: 0.45 }
    );
    if (scene.current) watcher.observe(scene.current);
    return () => {
      watcher.disconnect();
      clearTimeout(wait);
      cancelAnimationFrame(frame.current);
    };
  }, [drop]);

  return (
    <figure>
      <svg
        ref={scene}
        viewBox="0 0 640 716"
        role="img"
        aria-label="Three lines of working written on three rulers: 2x squared equals 10x, then x squared equals 5x, then x equals 5. A marble marked with a value of x rolls down them. The marble marked 0 breaks the last ruler."
        className="mx-auto block w-full max-w-[34rem] overflow-visible"
      >
        <clipPath id="above-desk">
          <rect y="-60" width="640" height="764" />
        </clipPath>
        <g clipPath="url(#above-desk)">
          <g transform="translate(120 480)">
            <AditiFigure mood={mood} />
          </g>
        </g>
        {RULERS.map((_, index) => (
          <Ruler key={index} index={index} broken={index === 2 && broken} dip={reached > index ? 1 : 0} />
        ))}

        <path d="M494 636 H626 L616 700 H504Z" fill="#1c2aa8" />
        <g ref={ball} transform="translate(92 -40)">
          <g ref={spin}>
            <circle r={R} fill="#2a3ce0" stroke="var(--ring, none)" strokeWidth="2.5" />
            <path d={`M-${R} 0 A${R} ${R} 0 0 0 ${R} 0 Q0 12 -${R} 0Z`} fill="#1c2aa8" />
            <text textAnchor="middle" y="10" fontSize="28" fontWeight="700" fill="#fff" style={{ fontFamily: "var(--font-baloo)" }}>
              {value}
            </text>
          </g>
          <ellipse cx="-8" cy="-12" rx="6" ry="4" fill="#fff" opacity="0.7" transform="rotate(-30)" />
        </g>
        <path d="M490 652 H630 L619 704 H501Z" fill="#2a3ce0" />
        <path d="M486 646 H634 V660 H486Z" fill="var(--chip, #14183d)" />
        <text x="560" y="689" textAnchor="middle" fontSize="21" fontWeight="600" fill="#fff">
          Answers
        </text>
        <rect x="0" y="702" width="640" height="5" rx="2.5" fill="var(--on-field)" />

        {RULERS.map((ruler, index) => {
          if (reached <= index) return null;
          const fails = index === 2 && value === 0;
          if (fails && !broken) return null;
          return (
            <g key={`${value}-${index}`} transform={`translate(${ruler.chip[0]} ${ruler.chip[1]})`}>
              <g className="pop" style={{ transformBox: "fill-box", transformOrigin: "center" }}>
                <rect x="-72" y="-24" width="144" height="46" rx="14" fill={fails ? "#cf1b33" : "var(--chip, #14183d)"} />
                <text y="8" textAnchor="middle" fontSize="24" fontWeight="600" fill="#fff">
                  {ruler.says[value]} {fails ? "✗" : "✓"}
                </text>
              </g>
            </g>
          );
        })}
      </svg>
      <figcaption className="mx-auto mt-5 max-w-[34rem]">
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" className="key key-white key-small" onClick={() => drop(0)}>
            Drop x = 0
          </button>
          <button type="button" className="key key-white key-small" onClick={() => drop(5)}>
            Drop x = 5
          </button>
        </div>
        <p aria-live="polite" className="mt-3 min-h-[3.25rem] font-medium">
          {story ? STORY[value] : "Roll a number through the working. A line that cannot hold it will break."}
        </p>
      </figcaption>
    </figure>
  );
}
