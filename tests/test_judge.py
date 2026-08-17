from src.models import Candidate
from src.select import judge

CONFIG = {"llm": {"select_max_retries": 2}}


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


CANDIDATES = [make("2508.00001"), make("2508.00002"), make("2508.00003")]


def test_returns_in_set_choice():
    provider = FakeProvider("ID: 2508.00002\nWHY: reports a 4x speedup.")
    assert judge(CANDIDATES, provider, CONFIG).arxiv_id == "2508.00002"


def test_retries_on_out_of_set_id_then_succeeds():
    provider = FakeProvider(
        "ID: 9999.99999\nWHY: hallucinated.",
        "ID: 2508.00003\nWHY: reports an error rate.",
    )
    assert judge(CANDIDATES, provider, CONFIG).arxiv_id == "2508.00003"
    assert provider.calls == 2


def test_tolerates_version_suffix_in_response():
    provider = FakeProvider("ID: 2508.00001v2\nWHY: fine.")
    assert judge(CANDIDATES, provider, CONFIG).arxiv_id == "2508.00001"


def test_falls_back_to_top_ranked_after_exhausting_retries():
    provider = FakeProvider("no id line here at all")
    assert judge(CANDIDATES, provider, CONFIG).arxiv_id == "2508.00001"
    assert provider.calls == 3


def test_empty_candidate_list_returns_none():
    assert judge([], FakeProvider("ID: x"), CONFIG) is None
