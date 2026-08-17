import pytest

from src.validate import cosine, ungrounded_numbers, validate

CONFIG = {
    "validation": {
        "max_length": 280,
        "similarity_threshold": 0.9,
        "banned_phrases": [
            "game changer",
            "revolutionary",
            "groundbreaking",
            "changes everything",
            "mind-blowing",
            "the future of",
            "huge",
            "exciting",
        ],
    }
}

ABSTRACT = (
    "We introduce SparseAttn, a sparse attention mechanism that prunes key-value "
    "pairs at inference time. On LongBench, SparseAttn reaches a 4x speedup over "
    "dense attention while retaining 97% of baseline accuracy. Gains are measured "
    "on sequences up to 32,000 tokens; the authors note that results are not "
    "evaluated beyond a single model family."
)

GOOD_DRAFT = (
    "A new paper introduces SparseAttn, which prunes key-value pairs at inference. "
    "It reports a 4x speedup over dense attention at 97% of baseline accuracy. "
    "The result is untested outside one model family.\n"
    "arXiv:2508.01234"
)


def test_good_draft_passes():
    passed, failures = validate(GOOD_DRAFT, ABSTRACT, CONFIG)
    assert passed, failures


# --- length ---

def test_rejects_over_length():
    passed, failures = validate("x" * 281 + " arXiv:2508.01234", ABSTRACT, CONFIG)
    assert not passed
    assert any(f.startswith("too_long") for f in failures)


# --- banned phrases ---

def test_rejects_banned_phrase():
    draft = GOOD_DRAFT.replace("A new paper introduces", "A groundbreaking paper introduces")
    passed, failures = validate(draft, ABSTRACT, CONFIG)
    assert not passed
    assert "banned_phrase:groundbreaking" in failures


def test_banned_phrase_is_case_insensitive():
    draft = "REVOLUTIONARY method reported.\narXiv:2508.01234"
    passed, failures = validate(draft, ABSTRACT, CONFIG)
    assert "banned_phrase:revolutionary" in failures


# --- D2 numeric grounding ---

def test_number_present_in_abstract_passes():
    assert ungrounded_numbers("a 4x speedup arXiv:2508.01234", ABSTRACT) == []


def test_number_absent_from_abstract_is_rejected():
    """The core safety property of the system."""
    draft = GOOD_DRAFT.replace("4x speedup", "7x speedup")
    passed, failures = validate(draft, ABSTRACT, CONFIG)
    assert not passed
    assert any(f.startswith("ungrounded_numbers") for f in failures)


def test_multiplier_symbol_variants_match():
    assert ungrounded_numbers("4x arXiv:2508.01234", ABSTRACT) == []
    assert ungrounded_numbers("4× arXiv:2508.01234", ABSTRACT) == []
    assert ungrounded_numbers("four times arXiv:2508.01234", ABSTRACT) == []


def test_wrong_multiplier_rejected_across_variants():
    assert ungrounded_numbers("7× speedup arXiv:2508.01234", ABSTRACT) == [7.0]


def test_percent_word_and_symbol_match():
    assert ungrounded_numbers("97% retained arXiv:2508.01234", ABSTRACT) == []
    assert ungrounded_numbers("97 percent retained arXiv:2508.01234", ABSTRACT) == []


def test_thousands_separator_variants_match():
    assert ungrounded_numbers("32,000 tokens arXiv:2508.01234", ABSTRACT) == []
    assert ungrounded_numbers("32000 tokens arXiv:2508.01234", ABSTRACT) == []


def test_arxiv_id_digits_are_not_treated_as_claims():
    assert ungrounded_numbers("A method with no numbers.\narXiv:2508.01234", ABSTRACT) == []


# --- URLs ---

@pytest.mark.parametrize(
    "url_text",
    ["https://arxiv.org/abs/2508.01234", "http://example.com", "www.example.com"],
)
def test_rejects_clickable_url(url_text):
    draft = f"A method was reported. {url_text}\narXiv:2508.01234"
    passed, failures = validate(draft, ABSTRACT, CONFIG)
    assert not passed
    assert "contains_url" in failures


# --- arXiv ID presence ---

def test_rejects_missing_arxiv_id():
    passed, failures = validate("A method was reported with 97% accuracy.", ABSTRACT, CONFIG)
    assert not passed
    assert "missing_arxiv_id" in failures


def test_accepts_four_digit_legacy_arxiv_id():
    passed, failures = validate("A method was reported.\narXiv:1412.6980", ABSTRACT, CONFIG)
    assert passed, failures


# --- D3 near-duplicate ---

def test_near_duplicate_rejected():
    embedding = [1.0, 0.0, 0.0]
    recent = [[0.99, 0.14, 0.0]]
    passed, failures = validate(GOOD_DRAFT, ABSTRACT, CONFIG, embedding, recent)
    assert not passed
    assert any(f.startswith("near_duplicate") for f in failures)


def test_unrelated_post_passes_similarity():
    embedding = [1.0, 0.0, 0.0]
    recent = [[0.0, 1.0, 0.0]]
    passed, failures = validate(GOOD_DRAFT, ABSTRACT, CONFIG, embedding, recent)
    assert passed, failures


def test_cosine_bounds():
    assert cosine([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine([0, 0], [1, 0]) == 0.0


def test_reports_all_failures_at_once():
    draft = "This groundbreaking work shows a 7x gain. https://x.com"
    passed, failures = validate(draft, ABSTRACT, CONFIG)
    assert not passed
    assert len(failures) >= 4
