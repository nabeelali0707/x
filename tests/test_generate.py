import pytest

from src.generate import (
    ExtractionError,
    extract,
    extract_first_usable,
    parse_extraction,
)
from src.models import Candidate

CONFIG = {
    "llm": {
        "extract_max_retries": 2,
        "null_limitation_max_attempts": 5,
    }
}

VALID = """{
  "method": "sparse attention pruning key-value pairs at inference",
  "headline_number": "4x speedup",
  "baseline": "dense attention",
  "stated_limitation": "not evaluated beyond a single model family",
  "domain": "efficient inference"
}"""


class FakeProvider:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = 0

    def complete(self, prompt, temperature, n=1):
        self.calls += 1
        return [self.responses[min(self.calls - 1, len(self.responses) - 1)]]


def make(arxiv_id):
    return Candidate(
        arxiv_id=arxiv_id,
        title="A method",
        abstract="x" * 500,
        categories=["cs.AI"],
        published_date="2026-08-17",
    )


# --- parsing ---

def test_parses_valid_json():
    facts = parse_extraction(VALID)
    assert facts.method.startswith("sparse attention")
    assert facts.headline_number == "4x speedup"
    assert facts.stated_limitation == "not evaluated beyond a single model family"


def test_strips_markdown_fences():
    assert parse_extraction(f"```json\n{VALID}\n```").headline_number == "4x speedup"


def test_ignores_prose_around_the_object():
    wrapped = f"Sure! Here is the JSON:\n{VALID}\nLet me know if you need more."
    assert parse_extraction(wrapped).domain == "efficient inference"


@pytest.mark.parametrize("literal", ["null", "N/A", "none", "not stated", ""])
def test_coerces_string_nulls(literal):
    raw = VALID.replace('"not evaluated beyond a single model family"', f'"{literal}"')
    assert parse_extraction(raw).stated_limitation is None


def test_rejects_missing_keys():
    with pytest.raises(ExtractionError, match="missing keys"):
        parse_extraction('{"method": "x"}')


def test_rejects_empty_method():
    raw = VALID.replace('"sparse attention pruning key-value pairs at inference"', '"null"')
    with pytest.raises(ExtractionError, match="method is empty"):
        parse_extraction(raw)


def test_rejects_non_json():
    with pytest.raises(ExtractionError, match="no JSON object"):
        parse_extraction("I could not find any facts.")


# --- retry ---

def test_retries_on_malformed_json():
    provider = FakeProvider("not json at all", VALID)
    facts = extract(make("2508.00001"), provider, CONFIG)
    assert facts.headline_number == "4x speedup"
    assert provider.calls == 2


def test_raises_after_exhausting_retries():
    provider = FakeProvider("still not json")
    with pytest.raises(ExtractionError):
        extract(make("2508.00001"), provider, CONFIG)
    assert provider.calls == 3


# --- C4 null-limitation skip branch ---

def test_advances_past_candidate_with_no_stated_limitation():
    no_limit = VALID.replace('"not evaluated beyond a single model family"', "null")
    provider = FakeProvider(no_limit, VALID)
    result = extract_first_usable([make("2508.00001"), make("2508.00002")], provider, CONFIG)
    assert result is not None
    candidate, facts = result
    assert candidate.arxiv_id == "2508.00002"
    assert facts.stated_limitation is not None


def test_advances_past_candidate_whose_extraction_fails():
    provider = FakeProvider("junk", "junk", "junk", VALID)
    result = extract_first_usable([make("2508.00001"), make("2508.00002")], provider, CONFIG)
    assert result[0].arxiv_id == "2508.00002"


def test_returns_none_when_all_candidates_lack_a_limitation():
    no_limit = VALID.replace('"not evaluated beyond a single model family"', "null")
    provider = FakeProvider(no_limit)
    candidates = [make(f"2508.0000{i}") for i in range(6)]
    assert extract_first_usable(candidates, provider, CONFIG) is None


def test_caps_attempts_at_configured_maximum():
    no_limit = VALID.replace('"not evaluated beyond a single model family"', "null")
    provider = FakeProvider(no_limit)
    candidates = [make(f"2508.0000{i}") for i in range(10)]
    extract_first_usable(candidates, provider, CONFIG)
    assert provider.calls == CONFIG["llm"]["null_limitation_max_attempts"]
