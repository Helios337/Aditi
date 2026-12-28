import base64
import json
import re

from app.config import get_settings
from app.models import ProblemModel
from app.services.openrouter_client import openrouter_chat_completion
from app.services.llm_utils import (
    LLMRateLimitError,
    LLMServiceError,
    call_with_rate_limit_retry,
)

__all__ = [
    "LLMRateLimitError",
    "LLMServiceError",
    "generate_explanation",
    "model_problem",
    "read_question",
    "read_working",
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

PLAN_PROMPT = """You turn a JEE maths question into a plan for a computer algebra system.
Return ONLY valid JSON:
{
  "subject": "math|physics|chemistry",
  "topic": "short topic label",
  "question_type": "solve_equation|differentiate|integrate|limit|simplify|other",
  "plan": [ step, ... ],
  "options": {"A": "value", "B": "value"},
  "llm_answer": "your own answer, worked out separately, or null",
  "needs_review_reason": "why a person should check this, or null"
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

Rules:
- At most 8 steps. A later step can use the result of step 1 as r_1, of step 2 as r_2, and so on.
- "pick" is optional: all, max, min, sum, product, count, count_integers, sum_integers.
- Trigonometric equations need "lower" and "upper".
- Extra conditions go in "equations" too, e.g. "x>0".
- Plain ASCII maths only: ^ for powers, sqrt(), ln(), |x|, floor(), pi, e, i. log means natural log; use log_2(x) for other bases.
- Write options as plain maths values. Use {} when there are none.
- If the question cannot be written this way, use "plan": [] and give llm_answer.
- If text is missing or a figure is needed, set needs_review_reason.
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
    if not settings.openrouter_api_key:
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


async def model_problem(question: str, feedback: str | None = None) -> ProblemModel:
    """Turn question text into a solver plan. ``feedback`` reports why the last plan failed."""
    settings = get_settings()
    if not settings.openrouter_api_key:
        raise LLMServiceError("Question solving is not set up. Add OPENROUTER_API_KEY to the backend settings.")
    content = f"Question:\n{question}"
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
        subject=text("subject") or "math",
        topic=text("topic") or "unknown",
        question_type=text("question_type") or "other",
        plan=[s for s in plan if isinstance(s, dict)] if isinstance(plan, list) else [],
        options={str(k): str(v) for k, v in options.items()} if isinstance(options, dict) else {},
        llm_answer=text("llm_answer"),
        needs_review_reason=text("needs_review_reason"),
    )


async def generate_explanation(
    ocr_text: str,
    problem: ProblemModel,
    final_answer: str | None,
    solve_steps: list[str],
    confidence_flag: str,
) -> str:
    settings = get_settings()
    if not settings.openrouter_api_key:
        steps = "\n".join(f"- {step}" for step in solve_steps)
        return f"Verified answer: {final_answer}\n\nSteps:\n{steps}"

    prompt = f"""Write a clear JEE-style explanation for a student.

OCR question:
{ocr_text}

Topic: {problem.topic} ({problem.question_type})
Confidence flag: {confidence_flag}
Final answer: {final_answer or "None — do not state a bare final numeric answer"}

Solver steps:
{chr(10).join(solve_steps)}

Rules:
- Ground the explanation ONLY in the solver steps above.
- If confidence_flag is needs_review, explain the approach but do NOT present an unverified final answer as certain.
- If confidence_flag is unverified, clearly say the answer was not independently verified.
- Use short numbered steps suitable for exam prep.
"""

    def _call() -> str:
        return openrouter_chat_completion(
            model=settings.openrouter_text_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )

    return (await call_with_rate_limit_retry(_call)).strip()
