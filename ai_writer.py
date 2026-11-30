"""Writes brand-new educational posts with Claude when the hand-written
library (evergreen.py / library.py) has no unused item left for a format.

- Topic discovery: today's (compliance-filtered) finance headlines are given as
  inspiration so topics stay timely, plus the list of everything already posted
  so Claude picks something new. history.py double-checks for repeats.
- Output is JSON constrained by a schema, in exactly the shape evergreen.py
  uses, so the same slide builders render it.
- Every generated post goes through compliance.py and a layout check (text
  must fit the slide) before it can be used; failures are retried with the
  error fed back, then the caller falls back to another post type.

Needs ANTHROPIC_API_KEY. Without it, generate() returns None."""
import json
import os
from typing import Dict, List, Optional

import compliance
import history

MODEL = "claude-opus-5-5"

ICONS = ["chart_up", "chart_down", "bar_chart", "coins", "piggy", "calendar",
         "shield", "scale", "bulb", "newspaper", "globe", "building", "road",
         "percent", "target", "check", "warning", "swap", "snowball", "pie",
         "grid", "book", "question", "rupee", "chat", "spark"]

SYSTEM = """You write Instagram carousel content for @tanted_investments, an Indian \
personal-finance education account for young earners. Audience: Indian retail \
investors and salaried people in their 20s-30s. Tone: friendly, plain English, no jargon \
without explaining it, Indian context (₹, lakh/crore, Indian products and rules).

Hard rules. The account is NOT SEBI-registered, so:
- Never name, recommend or rate any specific stock, mutual fund scheme, AMC, insurer, \
bank product, IPO, app or company. Talk about product TYPES only (e.g. "index funds", \
"term insurance").
- Never say or imply buy / sell / hold / subscribe / avoid, price targets, \
"best fund", "top picks", or any promised or expected return.
- No current or recent market prices, levels or returns of anything.
- Don't state numbers that change often (tax slabs, small-savings interest rates, \
repo rate level, GST rates) as facts. Describe them, or say they are revised and to \
check the official source. Long-standing, stable rules (e.g. ELSS 3-year lock-in, \
DICGC ₹5 lakh insurance, PPF 15-year tenure) are fine.
- Only write things you are confident are accurate for India today. If unsure about \
a fact, leave it out.
- Educational only: explain how things work and how to think about choices.

Style: every line is short and scannable. Respect the character limits in the schema \
descriptions strictly. No emojis, no hashtags, no quotation marks around whole items \
unless it is a myth being quoted."""

# --- JSON schemas per format ------------------------------------------------
def _s(desc: str) -> Dict:
    return {"type": "string", "description": desc}


_TITLE = {"type": "array", "items": _s("Max 16 characters per line."),
          "minItems": 2, "maxItems": 2,
          "description": "Cover headline split into exactly 2 short lines (hook)."}
_TOPIC = _s("2-5 word Pexels stock-photo search query that fits the post, e.g. "
            "'young professional budget planning'. No brand names, no crypto.")
_ITEM = {"type": "object", "additionalProperties": False,
         "required": ["a", "b"],
         "properties": {"a": _s("Item headline, max 34 characters."),
                        "b": _s("One-line explanation, max 60 characters.")}}


def _obj(props: Dict) -> Dict:
    return {"type": "object", "additionalProperties": False,
            "required": list(props), "properties": props}


SCHEMAS: Dict[str, Dict] = {
    "list": _obj({
        "title": _TITLE,
        "sub": _s("Cover subtitle, max 45 characters."),
        "items": {"type": "array", "items": _ITEM, "minItems": 5, "maxItems": 6},
        "topic": _TOPIC,
    }),
    "explainer": _obj({
        "event": _s("What happened, lowercase clause that follows 'When', e.g. "
                    "'RBI cuts the repo rate'. Max 30 characters."),
        "title": _TITLE,
        "what": _s("2 sentences explaining the concept simply. Max 220 characters."),
        "you": {"type": "array", "minItems": 3, "maxItems": 3, "items": _obj({
            "a": _s("Who/what is affected, max 28 characters."),
            "b": _s("How, max 60 characters."),
            "icon": {"type": "string", "enum": ICONS}})},
        "tip": _s("One practical thing to check, max 90 characters."),
        "topic": _TOPIC,
    }),
    "compare": _obj({
        "a": _s("First product TYPE, max 11 characters, e.g. 'FD'."),
        "b": _s("Second product TYPE, max 11 characters."),
        "title": _TITLE,
        "rows": {"type": "array", "minItems": 4, "maxItems": 4, "items": _obj({
            "aspect": _s("Aspect compared, max 18 characters."),
            "va": _s("Value for A, max 44 characters."),
            "vb": _s("Value for B, max 44 characters.")})},
        "take": _s("Neutral bottom line, 1-2 sentences, max 160 characters. "
                   "Never declare a winner."),
        "topic": _TOPIC,
    }),
    "quiz": _obj({
        "q": _s("Question, max 70 characters."),
        "options": {"type": "array", "items": _s("Option, max 30 characters."),
                    "minItems": 4, "maxItems": 4},
        "answer": {"type": "integer", "description": "Index 0-3 of the correct option."},
        "why": _s("Explanation of the answer, max 180 characters."),
    }),
    "term": _obj({
        "term": _s("Finance term, max 24 characters."),
        "def": _s("Plain-English definition, max 170 characters."),
        "eg": _s("Simple Indian example with hypothetical ₹ numbers, max 170 characters."),
    }),
    "thisorthat": _obj({
        "a": _s("Option A, max 14 characters."),
        "b": _s("Option B, max 14 characters."),
        "context": _s("One-line framing of the choice, max 70 characters."),
    }),
}

BRIEFS = {
    "checklist": ("list", "A save-worthy CHECKLIST / cheat sheet of practical steps "
                  "(e.g. documents before buying health insurance, before taking a home loan)."),
    "myths": ("list", "MYTHS vs reality or common MISTAKES. Item 'a' is the myth or "
              "mistake, 'b' is the reality or fix."),
    "situation": ("list", "A RELATABLE real-life money situation for young Indians "
                  "(e.g. first job in a new city, wedding budget, moving out) and "
                  "a simple step-by-step plan."),
    "ipoguide": ("list", "An IPO PROCESS explainer (how it works, terms, timelines, "
                 "categories, refunds). Process only, never about any specific IPO."),
    "explainer": ("explainer", "A 'WHAT IT MEANS FOR YOU' explainer of an economic or "
                  "policy event or concept (rates, inflation, rupee, budget, GST, "
                  "bond yields...). Use today's headlines for timely ideas, but explain "
                  "the concept generally, without stating current figures."),
    "compare": ("compare", "A side-by-side comparison of two product TYPES or approaches "
                "(never named products), e.g. NPS vs EPF, gold ETF vs physical gold."),
    "quiz": ("quiz", "A beginner-friendly multiple-choice finance quiz question."),
    "term": ("term", "One finance jargon word explained simply."),
    "thisorthat": ("thisorthat", "A 'this or that' money-habit or product-type choice "
                   "with no single right answer."),
}


def _key(post_type: str, d: Dict) -> str:
    if post_type == "quiz":
        return d["q"]
    if post_type == "term":
        return d["term"]
    if post_type in ("thisorthat", "compare"):
        return " vs ".join(sorted([d["a"].lower(), d["b"].lower()]))
    return " ".join(d["title"])


def _layout_errors(fmt: str, d: Dict) -> List[str]:
    """Measure text with the real slide fonts so nothing overflows."""
    import premium
    from PIL import Image, ImageDraw
    dr = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    errs = []

    def fits(text, size, max_w, label, bold=True):
        if dr.textlength(text, font=premium.font(size, bold)) > max_w:
            errs.append(f"{label} too long: {text!r}")

    for ln in d.get("title", []):
        fits(ln, 92, premium.W - 2 * premium.MARGIN, "title line")
    if fmt == "list":
        for it in d["items"]:
            fits(it["a"], 40, 732, "item headline")
    if fmt == "explainer":
        for it in d["you"]:
            fits(it["a"], 40, 732, "impact headline")
    if fmt == "compare":
        for k in ("a", "b"):
            fits(d[k], 40, 400, "compare label")
    if fmt == "quiz":
        for o in d["options"]:
            fits(f"A.  {o}", 40, 830, "quiz option")
        if not 0 <= d["answer"] <= 3:
            errs.append("answer index out of range")
    if fmt == "thisorthat":
        for k in ("a", "b"):
            fits(d[k], 84, premium.W - 2 * premium.MARGIN, "this-or-that option")
    return errs


def _client():
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None
    import anthropic
    return anthropic.Anthropic()


def generate(post_type: str, headlines: Optional[List[str]] = None,
             attempts: int = 3) -> Optional[Dict]:
    """Return a new, unused, validated item for post_type, or None."""
    client = _client()
    if client is None or post_type not in BRIEFS:
        return None
    fmt, brief = BRIEFS[post_type]
    done = history.titles(post_type) + history.titles()[-150:]
    heads = "\n".join(f"- {h}" for h in (headlines or [])[:25]) or "(none today)"
    user = (f"Write ONE new post.\n\nFormat: {brief}\n\n"
            f"Today's Indian finance headlines (inspiration only; never repeat a "
            f"headline's specific company, figure or recommendation):\n{heads}\n\n"
            f"Already posted - pick a clearly DIFFERENT topic from all of these:\n"
            + "\n".join(f"- {t}" for t in dict.fromkeys(done)) )
    messages = [{"role": "user", "content": user}]
    import anthropic
    for attempt in range(attempts):
        try:
            resp = client.beta.messages.create(
                model=MODEL, max_tokens=16000, system=SYSTEM, messages=messages,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                output_config={"effort": "medium",
                               "format": {"type": "json_schema", "schema": SCHEMAS[fmt]}},
            )
        except anthropic.APIStatusError as e:
            print(f"[warn] ai_writer: API error {e.status_code}: {e.message}")
            return None
        except anthropic.APIConnectionError as e:
            print(f"[warn] ai_writer: connection error: {e}")
            return None
        if resp.stop_reason != "end_turn":
            print(f"[warn] ai_writer: stop_reason={resp.stop_reason}")
            return None
        text = next((b.text for b in resp.content if b.type == "text"), "")
        try:
            d = json.loads(text)
        except json.JSONDecodeError:
            problems = ["response was not valid JSON"]
        else:
            problems = _layout_errors(fmt, d)
            hit = compliance.find_advice(json.dumps(d, ensure_ascii=False))
            if hit:
                problems.append(f"contains recommendation-style language: {hit!r}")
            if history.is_used(_key(post_type, d)):
                problems.append("this topic was already posted; choose another")
            if not problems:
                d["key"] = _key(post_type, d)
                d["source"] = "ai"
                return d
        print(f"[warn] ai_writer attempt {attempt + 1}: {problems}")
        messages += [{"role": "assistant", "content": text or "{}"},
                     {"role": "user", "content": "Fix these problems and return the "
                      "full JSON again:\n- " + "\n- ".join(problems)}]
    return None
