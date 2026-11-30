"""Guardrail against recommendation-style language. The account is not
SEBI-registered, so it must not publish buy/sell/subscribe calls, price
targets or return promises, even when they come from a news headline.

- news.get_headlines() drops headlines that match.
- posts.build() refuses to return a post whose caption matches, so the
  workflow fails loudly instead of publishing it."""
import re

_PATTERNS = [
    r"\bbuy or sell\b", r"\bsell or (buy|hold)\b",
    r"\b(stocks?|shares?|funds?|ipos?|picks?) to (buy|sell|avoid|bet on)\b",
    r"\b(should|must) you (buy|sell|subscribe|apply|invest)\b",
    r"\b(buy|sell|subscribe|apply|invest) (now|today)\b",
    r"\bsubscribe or (avoid|skip)\b", r"\b(avoid|skip) (this|the) ipo\b",
    r"\b(strong )?(buy|sell|accumulate|hold) (call|rating|recommendation)\b",
    r"\btarget price\b", r"\bprice target\b", r"\bmultibagger\b",
    r"\bgmp\b", r"\bgrey market premium\b",
    r"\bguaranteed (returns?|profits?)\b", r"\bsure[- ]?shot\b",
    r"\btop \d+ (stocks|funds|mutual funds|shares)\b",
    r"\bbest (stocks?|funds?|mutual funds?|shares?) (to|for)\b",
]
_RX = re.compile("|".join(_PATTERNS), re.IGNORECASE)


def find_advice(text: str) -> "str | None":
    """Return the first matching phrase, or None if the text looks clean."""
    m = _RX.search(text or "")
    return m.group(0) if m else None


def is_advice(text: str) -> bool:
    return find_advice(text) is not None


def check(text: str, where: str = "post") -> None:
    hit = find_advice(text)
    if hit:
        raise RuntimeError(f"compliance: {where} contains recommendation-style "
                           f"language ({hit!r}); refusing to publish")
