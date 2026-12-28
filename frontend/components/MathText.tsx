import type { ReactNode } from "react";

/** Read one group after ^ or _: "(x+1)", "-1", "12" or a single letter. */
function readGroup(text: string, start: number): [string, number] {
  let i = start;
  const sign = text[i] === "-" ? "-" : "";
  if (sign) i += 1;
  if (text[i] === "(") {
    let depth = 0;
    for (let j = i; j < text.length; j += 1) {
      if (text[j] === "(") depth += 1;
      if (text[j] === ")") depth -= 1;
      if (depth === 0) return [sign + text.slice(i + 1, j), j + 1];
    }
  }
  const match = /^(\d+(\.\d+)?|[a-zA-Z])/.exec(text.slice(i));
  return match ? [sign + match[0], i + match[0].length] : ["", start];
}

function tidy(text: string): string {
  return text
    .replace(/\bsqrt\b/g, "√")
    .replace(/\bint\b/g, "∫")
    .replace(/\bpi\b/g, "π")
    .replace(/->/g, "→")
    .replace(/<=/g, "≤")
    .replace(/>=/g, "≥")
    .replace(/\s*\*\s*/g, "·")
    .replace(/-/g, "−");
}

function render(text: string): ReactNode[] {
  const out: ReactNode[] = [];
  let plain = "";
  let i = 0;
  while (i < text.length) {
    const mark = text[i];
    if (mark === "^" || mark === "_") {
      const [group, end] = readGroup(text, i + 1);
      if (group) {
        out.push(tidy(plain));
        plain = "";
        const Tag = mark === "^" ? "sup" : "sub";
        out.push(<Tag key={i}>{render(group)}</Tag>);
        i = end;
        continue;
      }
    }
    plain += mark;
    i += 1;
  }
  out.push(tidy(plain));
  return out;
}

/** Fe2O3 -> Fe_2O_3 and Fe^3+ -> Fe^(3+), so that the numbers are set small. */
function markFormulas(text: string): string {
  return text
    .replace(/\^(\d*[+-])(?!\d)/g, "^($1)")
    .replace(/(?<![A-Za-z])(?:[A-Z][a-z]?\d*|[([](?:[A-Z][a-z]?\d*)+[)\]]\d*)+(?![a-z])/g, (formula) =>
      formula.replace(/([A-Za-z)\]])(\d+)/g, "$1_$2")
    );
}

/** Typed maths such as x^2 and sqrt(x), shown the way it is written by hand. */
export function MathText({ children, chemistry = false }: { children: string; chemistry?: boolean }) {
  return <span>{render(chemistry ? markFormulas(children) : children)}</span>;
}

/** Sentences that hold maths. Hyphens between letters stay hyphens. */
export function Prose({ children, chemistry = false }: { children: string; chemistry?: boolean }) {
  const text = children.replace(/\*\*/g, "").replace(/(?<=[A-Za-z]{2})-(?=[A-Za-z]{2})/g, "\u2010");
  return (
    <span className="whitespace-pre-line">
      <MathText chemistry={chemistry}>{text}</MathText>
    </span>
  );
}
