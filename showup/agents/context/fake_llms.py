"""Fake LLM for ContextGraph — stub until Stage 6."""


class FakeContextLLM:
    """Stub for ContextGraph's LLM. Raises NotImplementedError until Stage 6."""

    def summarise(self, messages: list) -> str:
        raise NotImplementedError("FakeContextLLM is not implemented until Stage 6")

    def score_urgency(self, topic: object) -> int:
        raise NotImplementedError("FakeContextLLM is not implemented until Stage 6")
