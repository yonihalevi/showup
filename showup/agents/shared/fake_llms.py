"""Fake LLM implementations backed by fixture JSON files.

Each class is a deterministic lookup table keyed on scenario name.
Real LLM calls are introduced one graph at a time in Stages 4, 6, and 7.
"""

import json
from dataclasses import dataclass
from pathlib import Path

_DEFAULT_FIXTURES_DIR = (
    Path(__file__).parent.parent.parent.parent / "tests" / "integration" / "fixtures"
)


# ─── Shared decision types ───────────────────────────────────────────────────


@dataclass
class StructureDecision:
    topic_label: str
    action_category: str
    urgency_score: int


# ─── FakeStructureLLM ────────────────────────────────────────────────────────


class FakeStructureLLM:
    """Returns the hardcoded StructureDecision from the scenario fixture.

    Used by StructureGraph (Stage 4) before real LLMs are wired in.
    """

    def __init__(self, scenario: str, fixtures_dir: Path | None = None) -> None:
        self.scenario = scenario
        fixtures_dir = fixtures_dir or _DEFAULT_FIXTURES_DIR
        fixture_path = fixtures_dir / f"{scenario}.json"
        with open(fixture_path) as f:
            fixture = json.load(f)
        raw = fixture["expected_llm_decisions"]
        self._decision = StructureDecision(
            topic_label=raw["topic_label"],
            action_category=raw["action_category"],
            urgency_score=raw["urgency_score"],
        )

    async def decide(self, messages: list) -> StructureDecision:
        """Return the fixture decision regardless of message content."""
        return self._decision


# ─── FakeContextLLM (stub — filled in Stage 6) ───────────────────────────────


class FakeContextLLM:
    """Stub for ContextGraph's LLM. Raises NotImplementedError until Stage 6."""

    def summarise(self, messages: list) -> str:
        raise NotImplementedError("FakeContextLLM is not implemented until Stage 6")

    def score_urgency(self, topic: object) -> int:
        raise NotImplementedError("FakeContextLLM is not implemented until Stage 6")


# ─── FakeSessionLLM (stub — filled in Stage 7) ───────────────────────────────


class FakeSessionLLM:
    """Stub for SessionGraph's LLM. Raises NotImplementedError until Stage 7."""

    def draft_reply(self, action: object) -> str:
        raise NotImplementedError("FakeSessionLLM is not implemented until Stage 7")
