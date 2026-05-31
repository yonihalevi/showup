"""StructureGraph — organises new messages into threads and topics.

Usage:
    llm   = get_structure_llm(scenario)
    graph = build_structure_graph(session, llm)
    result_state = await graph.ainvoke(initial_state)

Select the LLM backend via STRUCTURE_LLM env var (fake | gemini | ollama).
"""

import os
from typing import Any

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from showup.agents.structure.fake_llms import FakeStructureLLM
from showup.agents.structure.nodes import (
    StructureState,
    assign_topics,
    reconstruct_threads,
    store_body_previews,
    upsert_contacts,
)


def get_structure_llm(scenario: str) -> Any:
    """Return the LLM used by StructureGraph.

    STRUCTURE_LLM=fake   (default) → FakeStructureLLM — fixture lookup, no API calls
    STRUCTURE_LLM=gemini           → GeminiStructureLLM — requires GEMINI_API_KEY
    STRUCTURE_LLM=ollama           → OllamaStructureLLM — local or cloud via OLLAMA_HOST
    """
    backend = os.environ.get("STRUCTURE_LLM", "fake")
    if backend == "fake":
        return FakeStructureLLM(scenario)
    if backend == "gemini":
        from showup.agents.structure.real_llms import GeminiStructureLLM

        return GeminiStructureLLM()
    if backend == "ollama":
        from showup.agents.structure.real_llms import OllamaStructureLLM

        return OllamaStructureLLM()
    raise ValueError(
        f"Unknown STRUCTURE_LLM backend: {backend!r}. Set STRUCTURE_LLM=fake|gemini|ollama in .env"
    )


def build_structure_graph(session: AsyncSession, llm: Any):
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
