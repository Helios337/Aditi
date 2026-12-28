import base64
import json
import re

from app.config import get_settings
from app.models import ProblemModel, SolveResult
from app.services.openrouter_client import openrouter_chat_completion
from app.services.llm_utils import (
    LLMRateLimitError,
    LLMServiceError,
    call_with_rate_limit_retry,
)

__all__ = [
    "LLMRateLimitError",
    "LLMServiceError",
    "model_problem",
    "read_question",
    "read_working",
    "write_lesson",
]

READ_PROMPT = """Transcribe the exam question in this image. Return ONLY valid JSON:
{"text": "full question text, including any options", "confidence": 0.0, "needs_diagram": false}

Rules:
- Copy the question. Do not solve it.
- Write maths in plain ASCII: x^2, sqrt(x), (a+b)/(c), int_0^1, <=, pi. No LaTeX.
- confidence is 0 to 1: how sure you are that every symbol is right.
- needs_diagram is true when the question cannot be answered without a figure.
"""

READ_WORKING_PROMPT = """This image shows a student's handwritten maths working.
Return ONLY valid JSON: {"lines": ["first line", "second line"], "confidence": 0.0}

Rules:
- Copy every line EXACTLY as written, one string per line, in order.
- The student may have made mistakes. NEVER correct, complete or simplify anything.
  If a line is wrong, copy the wrong line. The mistakes are what we are looking for.
- The first line must be the question or the starting equation.
- Write maths in plain ASCII: x^2, sqrt(x), (a+b)/(c), <=, pi, "x = 2 or x = 3".
- Write integrals as ∫ f(x) dx or ∫_0^1 f(x) dx. Leave out sentences and crossed-out work.
"""

LEVELS = {
    "auto": "the class this question comes from. Work that out from the question",
    "kg": "a child in kindergarten, aged 4 to 6. Use tiny sentences and things they can count or see",
    "jee": "a student preparing for JEE. Be exact and quick, name the concept, and give the exam shortcut when there is one",
    "neet": "a student preparing for NEET. Be exact, use NCERT terms, and say why the wrong options are wrong",
}


def describe_level(level: str) -> str:
    if level in LEVELS:
        return LEVELS[level]
    age = int(level) + 5
    style = ("Use short sentences and everyday objects. No algebra" if age <= 10 else
             "Use simple words and explain each new term" if age <= 13 else
             "Use the methods and terms of the school syllabus for that class")
    return f"a student in Class {level} in India, about {age} years old. {style}"


PLAN_PROMPT = """You solve school questions from kindergarten to JEE and NEET, in any subject.
When a question can be calculated, you also write the calculation as a plan for a computer algebra system, which checks it.
Return ONLY valid JSON:
{
  "subject": "maths|physics|chemistry|biology|english|history|... (one lower-case word)",
  "topic": "short topic label",
  "question_type": "calculate|explain|fact|other",
  "plan": [ step, ... ],
  "options": {"A": "value", "B": "value"},
  "llm_answer": "your own answer, worked out separately. Short: the result only, or one or two sentences",
  "needs_review_reason": "what is missing from the question, or null"
}

Each step is one of:
{"op":"evaluate","expr":"..."}
{"op":"solve","equations":["x+y=5","x y=6"],"unknowns":["x","y"],"report":"x^3+y^3"}
{"op":"solve","equations":["2sin(x)=1"],"var":"x","lower":"0","upper":"2pi","pick":"count"}
{"op":"differentiate","expr":"...","var":"x","order":1,"at":"1"}
{"op":"integrate","expr":"...","var":"x","lower":"0","upper":"pi/2"}
{"op":"limit","expr":"...","var":"x","point":"0"}   (point may be "oo"; optional "direction":"left|right")
{"op":"sum","expr":"1/(k(k+1))","var":"k","lower":"1","upper":"oo"}
{"op":"maximum"|"minimum","expr":"...","var":"x","lower":"0","upper":"2"}   ("report":"where" gives the point)
{"op":"inequality","expr":"x^2-7x+10<=0","var":"x","pick":"count_integers"}
{"op":"determinant","matrix":[["1","2"],["k","3"]]}
{"op":"formula","expr":"u + a t","values":{"u":"5 m/s","a":"2 m/s^2","t":"3 s"},"unit":"m/s"}
{"op":"balance","equation":"Fe + O2 -> Fe2O3"}   (optional "report":"O2" gives its number, "report":"sum" the total)
{"op":"molar_mass","formula":"Ca(OH)2"}

Rules:
- At most 8 steps. A later step can use the result of step 1 as r_1, of step 2 as r_2, and so on.
- Use "formula" for every physics or chemistry calculation. It checks the units, so:
  give EVERY quantity in "values" with its unit, constants too: "g":"9.8 m/s^2", "R":"8.314 J/(mol K)".
  Name values with one letter, or a form such as v_0 or m_1. Never use e or i as a name.
  Pass on an earlier result as "v":"r_1". Give temperatures in K, never in °C. "unit" is the unit the answer needs, or "".
- "pick" is optional: all, max, min, sum, product, count, count_integers, sum_integers.
- Trigonometric equations need "lower" and "upper".
- Extra conditions go in "equations" too, e.g. "x>0".
- Plain ASCII maths only: ^ for powers, sqrt(), ln(), |x|, floor(), pi, e, i. log means natural log; use log_2(x) for other bases.
- Angles are in radians. Write 30 degrees as pi/6.
- If the question asks for several things, plan all of them. Give each step that answers a part a "label", e.g. "label":"distance".
- Copy the options as they are written. Use {} when there are none.
- If the question cannot be calculated (facts, reasons, essays, diagrams), use "plan": [] and give llm_answer.
- For multiple choice, start llm_answer with the letter, such as "(B) 4".
- Set needs_review_reason only when a figure, table or number is missing.
"""

LESSON_PROMPT = """You are Aditi, a kind and exact teacher. Teach the question to {level}.
Return ONLY valid JSON:
{{
  "answer": "the final answer. Short: the result, or at most three sentences. For multiple choice start with the letter, such as (B)",
  "hints": ["a nudge about how to start", "the idea or rule to use", "the first step, without the answer"],
  "steps": [{{"text": "one small step", "why": "the reason for this step, in one sentence"}}],
  "trap": "the mistake students most often make here, in one sentence",
  "practice": "one new question of the same kind and difficulty, without its answer"
}}

Rules:
- 2 to 8 steps. One idea in each. The last step reaches the answer.
- No hint may give the answer away.
- Match the words and methods to the student. Do not use methods that their class has not met.
- Write in the language of the question.
- Plain text. Write maths as x^2, sqrt(x), (a+b)/(c), pi, and chemistry as H2O, Fe^3+. No LaTeX, no Markdown.
- If the question has more than one part, answer every part.
"""


def _extract_json(raw: str) -> dict:
    """Find the JSON object in a reply that may also hold reasoning or code fences."""
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise LLMServiceError("The AI service returned an unreadable reply. Please try again.")
    text = raw[start : end + 1]
    for candidate in (text, re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", text)):  # stray LaTeX backslashes
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    raise LLMServiceError("The AI service returned an unreadable reply. Please try again.")


def _image_data_url(image_bytes: bytes, content_type: str) -> str:
    mime_type = content_type if content_type.startswith("image/") else "image/jpeg"
    encoded = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def _confidence(data: dict) -> float:
    try:
        return max(0.0, min(1.0, float(data.get("confidence", 0.5))))
    except (TypeError, ValueError):
        return 0.5


async def _ask_about_image(prompt: str, image_bytes: bytes, content_type: str) -> dict:
    settings = get_settings()
    if not settings.ai_ready:
        raise LLMServiceError("Photo reading is not set up. Add OPENROUTER_API_KEY to the backend settings.")
    data_url = _image_data_url(image_bytes, content_type)

    def _call() -> str:
        return openrouter_chat_completion(
            model=settings.openrouter_vision_model,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]}],
            json_mode=True,
            temperature=0.0,
        )

    return _extract_json(await call_with_rate_limit_retry(_call))


async def read_question(image_bytes: bytes, content_type: str) -> tuple[str, float, bool]:
    """Return (question text, confidence, needs a diagram)."""
    data = await _ask_about_image(READ_PROMPT, image_bytes, content_type)
    text = str(data.get("text") or "").strip()
    return text, _confidence(data) if text else 0.0, bool(data.get("needs_diagram"))


async def read_working(image_bytes: bytes, content_type: str) -> tuple[list[str], float]:
    """Return the student's lines as written, mistakes included."""
    data = await _ask_about_image(READ_WORKING_PROMPT, image_bytes, content_type)
    lines = data.get("lines")
    clean = [str(x).strip()[:400] for x in lines if str(x).strip()] if isinstance(lines, list) else []
    return clean[:20], _confidence(data) if clean else 0.0


async def model_problem(question: str, level: str = "auto", feedback: str | None = None) -> ProblemModel:
    """Turn question text into a solver plan. ``feedback`` reports why the last plan failed."""
    settings = get_settings()
    if not settings.ai_ready:
        raise LLMServiceError("Question solving is not set up. Add OPENROUTER_API_KEY to the backend settings.")
    content = f"The student is {describe_level(level)}.\n\nQuestion:\n{question}"
    if feedback:
        content += f"\n\nYour last plan failed with: {feedback}\nReturn a corrected plan."

    def _call() -> str:
        return openrouter_chat_completion(
            model=settings.openrouter_text_model,
            messages=[{"role": "system", "content": PLAN_PROMPT}, {"role": "user", "content": content}],
            json_mode=True,
            temperature=0.1,
        )

    data = _extract_json(await call_with_rate_limit_retry(_call))
    plan = data.get("plan")
    options = data.get("options")

    def text(key: str) -> str | None:
        value = data.get(key)
        return str(value).strip() or None if value not in (None, "null") else None

    return ProblemModel(
        subject=(text("subject") or "general").lower()[:40],
        topic=(text("topic") or "Question")[:80],
        question_type=text("question_type") or "other",
        plan=[s for s in plan if isinstance(s, dict)] if isinstance(plan, list) else [],
        options={str(k): str(v) for k, v in options.items()} if isinstance(options, dict) else {},
        llm_answer=text("llm_answer"),
        needs_review_reason=text("needs_review_reason"),
    )


async def write_lesson(question: str, level: str, problem: ProblemModel, result: SolveResult) -> dict:
    """Answer, hints and steps for the student. An unchecked first answer is not shown to the model."""
    settings = get_settings()
    content = f"Question:\n{question}"
    if result.verified:
        content += (f"\n\nA calculation gave this answer, and it was checked: {result.final_answer}\n"
                    + "\n".join(result.solve_steps)
                    + "\nYour steps should reach it. If you are sure that it does not answer the question, "
                      "give your own answer instead.")

    def _call() -> str:
        return openrouter_chat_completion(
            model=settings.openrouter_text_model,
            messages=[{"role": "system", "content": LESSON_PROMPT.format(level=describe_level(level))},
                      {"role": "user", "content": content}],
            json_mode=True,
            temperature=0.3,
        )

    data = _extract_json(await call_with_rate_limit_retry(_call))

    def text(value, limit: int = 1500) -> str | None:
        return str(value).strip()[:limit] or None if isinstance(value, (str, int, float)) and value != "null" else None

    steps = []
    for item in data.get("steps") if isinstance(data.get("steps"), list) else []:
        body = text(item.get("text")) if isinstance(item, dict) else text(item)
        if body:
            steps.append({"text": body, "why": (text(item.get("why")) if isinstance(item, dict) else None) or ""})
    hints = [h for h in map(text, data.get("hints") if isinstance(data.get("hints"), list) else []) if h]
    answer = text(data.get("answer"))
    if not answer or not steps:
        raise LLMServiceError("The AI service returned an incomplete reply. Please try again.")
    return {"answer": answer, "hints": hints[:3], "steps": steps[:12], "trap": text(data.get("trap")),
            "practice": text(data.get("practice"))}
