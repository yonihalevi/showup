"""Fake LLM for StructureGraph — deterministic fixture lookup, no API calls."""

import json
from dataclasses import dataclass
from pathlib import Path

_DEFAULT_FIXTURES_DIR = (
    Path(__file__).parent.parent.parent.parent / "tests" / "integration" / "fixtures"
)


@dataclass
class StructureDecision:
    topic_label: str
    action_category: str
    urgency_score: int


class FakeStructureLLM:
    """Returns the hardcoded StructureDecision from the scenario fixture."""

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
        return self._decision
