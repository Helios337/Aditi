"use client";

import { useState } from "react";

import { Aditi } from "@/components/Aditi";
import { Confetti } from "@/components/Confetti";
import { Notebook } from "@/components/Notebook";

const LINES = ["(x + 3)^2 = 25", "x^2 + 9 = 25", "x^2 = 16", "x = ±4"];
const WRONG = 2;

const REPLIES: Record<number, string> = {
  1: "That is the question itself. I only copied it.",
  3: "I took 9 from both sides. That step is fine, so look further up.",
  4: "Both square roots of 16 are there. Look further up.",
};

/** A one-question taste of Teach Aditi for the home page. */
export function MiniTeach() {
  const [picked, setPicked] = useState<number | null>(null);
  const found = picked === WRONG;
  return (
    <div className="relative grid items-end gap-x-8 gap-y-6 lg:grid-cols-[1.15fr_1fr]">
      {found ? <Confetti /> : null}
      <div className="flex items-end gap-5">
        <Aditi mood={found ? "proud" : picked ? "sure" : "happy"} look={[7, 2]} className="w-32 shrink-0 sm:w-52" />
        <p aria-live="polite" className="speech mb-8 min-w-0 flex-1 text-lg">
          <span key={picked} className="rise block">
            {found
              ? "Oh! (x + 3)² has a middle term, 6x. I lost it. Thank you!"
              : picked
                ? REPLIES[picked]
                : "I got x = 4 and x = −4. I am sure it is right. Is it? Tap the line where I went wrong."}
          </span>
        </p>
      </div>
      <Notebook
        marking={found}
        lines={LINES.map((text, index) => ({
          text,
          status: index === 0 ? "start" : found && index + 1 === WRONG ? "wrong" : undefined,
        }))}
        onPick={found ? undefined : setPicked}
        picked={picked}
      />
    </div>
  );
}
