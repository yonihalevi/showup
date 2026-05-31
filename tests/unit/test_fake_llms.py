"""Tests for fake LLM stubs.

FakeStructureLLM, FakeContextLLM, and FakeSessionLLM are test doubles —
their decision logic is not tested here (the real LLM decisions will be
validated in pipeline integration tests in Stages 4, 6, and 7).

We only verify that the stubs raise the right errors until they are implemented.
"""

import pytest

from showup.agents.context.fake_llms import FakeContextLLM
from showup.agents.session.fake_llms import FakeSessionLLM


def test_fake_context_llm__summarise__raises_not_implemented_until_stage_6():
    print("\n[STUB] FakeContextLLM.summarise — not implemented until Stage 6")
    with pytest.raises(NotImplementedError, match="Stage 6"):
        FakeContextLLM().summarise(messages=[])
    print("  → NotImplementedError with Stage 6 hint ✓")


def test_fake_context_llm__score_urgency__raises_not_implemented_until_stage_6():
    print("\n[STUB] FakeContextLLM.score_urgency — not implemented until Stage 6")
    with pytest.raises(NotImplementedError, match="Stage 6"):
        FakeContextLLM().score_urgency(topic=None)
    print("  → NotImplementedError with Stage 6 hint ✓")


def test_fake_session_llm__draft_reply__raises_not_implemented_until_stage_7():
    print("\n[STUB] FakeSessionLLM.draft_reply — not implemented until Stage 7")
    with pytest.raises(NotImplementedError, match="Stage 7"):
        FakeSessionLLM().draft_reply(action=None)
    print("  → NotImplementedError with Stage 7 hint ✓")
