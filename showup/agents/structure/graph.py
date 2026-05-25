"""StructureGraph — organises new messages into threads and topics.

Usage:
    llm   = get_structure_llm(scenario)
    graph = build_structure_graph(session, llm)
    result_state = await graph.ainvoke(initial_state)

Swap the LLM by setting STRUCTURE_LLM=real (Stage 9+); default is "fake".
"""

import os

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from showup.agents.shared.fake_llms import FakeStructureLLM
from showup.agents.structure.nodes import (
    StructureState,
    assign_topics,
    reconstruct_threads,
    store_body_previews,
    upsert_contacts,
)


def get_structure_llm(scenario: str) -> FakeStructureLLM:
    """Return the LLM used by StructureGraph.

    STRUCTURE_LLM=fake  (default) → FakeStructureLLM, fixture lookup, no API calls
    STRUCTURE_LLM=real            → real Claude via Anthropic API (Stage 9+)
    """
    if os.environ.get("STRUCTURE_LLM", "fake") == "real":
        raise NotImplementedError("Real Claude LLM for StructureGraph is introduced in Stage 9")
    return FakeStructureLLM(scenario)


def build_structure_graph(session: AsyncSession, llm: FakeStructureLLM):
    """Compile and return the StructureGraph for one sync cycle.

    The session and llm are captured in closures; the caller does not need to
    thread them through the state dict.

    Node sequence:
        reconstruct_threads → assign_topics → upsert_contacts → store_body_previews
    """

    async def _reconstruct_threads(state: StructureState) -> dict:
        return await reconstruct_threads(state, session)

    async def _assign_topics(state: StructureState) -> dict:
        return await assign_topics(state, session, llm)

    async def _upsert_contacts(state: StructureState) -> dict:
        return await upsert_contacts(state, session)

    async def _store_body_previews(state: StructureState) -> dict:
        return await store_body_previews(state, session)

    builder = StateGraph(StructureState)
    builder.add_node("reconstruct_threads", _reconstruct_threads)
    builder.add_node("assign_topics", _assign_topics)
    builder.add_node("upsert_contacts", _upsert_contacts)
    builder.add_node("store_body_previews", _store_body_previews)

    builder.add_edge(START, "reconstruct_threads")
    builder.add_edge("reconstruct_threads", "assign_topics")
    builder.add_edge("assign_topics", "upsert_contacts")
    builder.add_edge("upsert_contacts", "store_body_previews")
    builder.add_edge("store_body_previews", END)

    return builder.compile()
