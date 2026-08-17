from __future__ import annotations

import re
from typing import List, Optional, Sequence, Tuple

ARXIV_ID_RE = re.compile(r"arXiv:\d{4}\.\d{4,5}", re.IGNORECASE)
URL_RE = re.compile(r"(https?://|www\.)", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")

WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000,
}


QUANTIFIER = r"(?:times|fold|x|×|percent|%)"


def _numbers_in(text: str, word_numbers_always: bool) -> set[float]:
    found = {float(tok.replace(",", "")) for tok in NUMBER_RE.findall(text)}
    lowered = text.lower()
    for word, value in WORD_NUMBERS.items():
        # In a draft, bare "one model family" is prose, not a claim; only a
        # word number carrying a quantifier ("four times") asserts a figure.
        pattern = rf"\b{word}\b" if word_numbers_always else rf"\b{word}\s+{QUANTIFIER}\b"
        if re.search(pattern, lowered):
            found.add(float(value))
    return found


def ungrounded_numbers(draft: str, abstract: str) -> List[float]:
    """Numbers in the draft with no counterpart in the source abstract.

    The arXiv ID is stripped first — its digits are metadata, not a claim.
    Word numbers are read permissively in the abstract and strictly in the
    draft, so "four times" grounds "4x" without prose "one" raising a failure.
    """
    body = ARXIV_ID_RE.sub(" ", draft)
    return sorted(
        _numbers_in(body, word_numbers_always=False)
        - _numbers_in(abstract, word_numbers_always=True)
    )


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def validate(
    draft: str,
    abstract: str,
    config: dict,
    draft_embedding: Optional[Sequence[float]] = None,
    recent_embeddings: Optional[Sequence[Sequence[float]]] = None,
) -> Tuple[bool, List[str]]:
    cfg = config["validation"]
    failures: List[str] = []

    if len(draft) > cfg["max_length"]:
        failures.append(f"too_long:{len(draft)}")

    lowered = draft.lower()
    for phrase in cfg["banned_phrases"]:
        if phrase.lower() in lowered:
            failures.append(f"banned_phrase:{phrase}")

    ungrounded = ungrounded_numbers(draft, abstract)
    if ungrounded:
        failures.append(f"ungrounded_numbers:{ungrounded}")

    if URL_RE.search(draft):
        failures.append("contains_url")

    if not ARXIV_ID_RE.search(draft):
        failures.append("missing_arxiv_id")

    if draft_embedding is not None and recent_embeddings:
        threshold = cfg["similarity_threshold"]
        peak = max(cosine(draft_embedding, prior) for prior in recent_embeddings)
        if peak > threshold:
            failures.append(f"near_duplicate:{peak:.3f}")

    return (not failures), failures
