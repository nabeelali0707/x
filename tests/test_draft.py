from src.generate import clean_draft, draft
from src.models import Candidate, ExtractedFacts
from src.validate import validate

CONFIG = {
    "llm": {"temperature": 0.75, "draft_candidates": 5},
    "validation": {
        "max_length": 280,
        "similarity_threshold": 0.9,
        "banned_phrases": ["game changer", "revolutionary", "groundbreaking", "huge"],
    },
}

ABSTRACT = (
    "We present SparseAttn, a sparse attention mechanism that prunes key-value pairs "
    "at inference time. On LongBench it achieves a 4x speedup over dense attention "
    "while retaining 97% of baseline accuracy. Results are reported for a single "
    "model family."
)

FACTS = ExtractedFacts(
    method="sparse attention pruning key-value pairs at inference",
    headline_number="4x speedup",
    baseline="dense attention",
    stated_limitation="reported for a single model family",
    domain="efficient inference",
)

CANDIDATE = Candidate(
    arxiv_id="2508.01234",
    title="SparseAttn",
    abstract=ABSTRACT,
    categories=["cs.LG"],
    published_date="2026-08-17",
)

GOOD = (
    "A new paper introduces SparseAttn, which prunes key-value pairs during inference. "
    "It reports a 4x speedup over dense attention while keeping 97% of baseline "
    "accuracy.\narXiv:2508.01234"
)


class CountingProvider:
    def __init__(self, response=GOOD):
        self.response = response
        self.prompts = []

    def complete(self, prompt, temperature, n=1):
        self.prompts.append((prompt, temperature, n))
        return [self.response] * n


def test_generates_configured_number_of_candidates():
    provider = CountingProvider()
    drafts = draft(CANDIDATE, FACTS, provider, CONFIG)
    assert len(drafts) == 5


def test_uses_configured_temperature():
    provider = CountingProvider()
    draft(CANDIDATE, FACTS, provider, CONFIG)
    assert provider.prompts[0][1] == 0.75


def test_prompt_carries_facts_exemplars_and_id():
    provider = CountingProvider()
    draft(CANDIDATE, FACTS, provider, CONFIG)
    prompt = provider.prompts[0][0]
    assert "arXiv:2508.01234" in prompt
    assert "sparse attention pruning key-value pairs" in prompt
    assert "EXAMPLE 1" in prompt
    assert "reported for a single model family" in prompt


def test_generated_draft_passes_validation():
    provider = CountingProvider()
    for text in draft(CANDIDATE, FACTS, provider, CONFIG):
        passed, failures = validate(text, ABSTRACT, CONFIG)
        assert passed, failures


# --- clean_draft ---

def test_strips_code_fences():
    assert clean_draft("```\nA post.\narXiv:2508.01234\n```") == "A post.\narXiv:2508.01234"


def test_strips_leading_label():
    assert clean_draft("Here is the post: A post.") == "A post."
    assert clean_draft("POST: A post.") == "A post."


def test_strips_wrapping_quotes():
    assert clean_draft('"A post.\narXiv:2508.01234"') == "A post.\narXiv:2508.01234"


def test_collapses_blank_lines_and_trims():
    assert clean_draft("  A post.  \n\n\n  arXiv:2508.01234  ") == "A post.\narXiv:2508.01234"
