# Graph Report - .  (2026-05-27)

## Corpus Check
- 2 files · ~54,193 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 614 nodes · 991 edges · 62 communities (51 shown, 11 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 146 edges (avg confidence: 0.5)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Connector Base Layer|Connector Base Layer]]
- [[_COMMUNITY_Structure Graph & LLM Tests|Structure Graph & LLM Tests]]
- [[_COMMUNITY_Message Normalization & Sync|Message Normalization & Sync]]
- [[_COMMUNITY_RLS & DB Integration Tests|RLS & DB Integration Tests]]
- [[_COMMUNITY_Alembic Migrations|Alembic Migrations]]
- [[_COMMUNITY_Getting Started Slides|Getting Started Slides]]
- [[_COMMUNITY_Action Framework|Action Framework]]
- [[_COMMUNITY_Embedding Service|Embedding Service]]
- [[_COMMUNITY_ShowUp Eng Deck|ShowUp Eng Deck]]
- [[_COMMUNITY_ShowUp Hebrew Deck|ShowUp Hebrew Deck]]
- [[_COMMUNITY_Fake LLMs & Context Graph|Fake LLMs & Context Graph]]
- [[_COMMUNITY_Slide Package Dependencies|Slide Package Dependencies]]
- [[_COMMUNITY_Slide TypeScript Config|Slide TypeScript Config]]
- [[_COMMUNITY_Session Approve Fixtures|Session Approve Fixtures]]
- [[_COMMUNITY_Session Skip Fixtures|Session Skip Fixtures]]
- [[_COMMUNITY_Topic Deduplication Fixtures|Topic Deduplication Fixtures]]
- [[_COMMUNITY_FYI Action Fixtures|FYI Action Fixtures]]
- [[_COMMUNITY_Multi-User Isolation Fixtures|Multi-User Isolation Fixtures]]
- [[_COMMUNITY_Needs Delegation Fixtures|Needs Delegation Fixtures]]
- [[_COMMUNITY_Needs Reply Fixtures|Needs Reply Fixtures]]
- [[_COMMUNITY_Needs Summary Fixtures|Needs Summary Fixtures]]
- [[_COMMUNITY_Unit Test Fixtures Loader|Unit Test Fixtures Loader]]
- [[_COMMUNITY_Scheduler Jobs|Scheduler Jobs]]
- [[_COMMUNITY_Migration Integration Tests|Migration Integration Tests]]
- [[_COMMUNITY_Test Conftest|Test Conftest]]
- [[_COMMUNITY_Initial DB Migration|Initial DB Migration]]
- [[_COMMUNITY_Claude Settings Local|Claude Settings Local]]
- [[_COMMUNITY_Claude Settings Hooks|Claude Settings Hooks]]
- [[_COMMUNITY_DB Session|DB Session]]
- [[_COMMUNITY_App Config|App Config]]
- [[_COMMUNITY_Slide Folder Index|Slide Folder Index]]
- [[_COMMUNITY_Slides Vercel Config|Slides Vercel Config]]
- [[_COMMUNITY_Connector Base Rationale A|Connector Base Rationale A]]
- [[_COMMUNITY_Connector Base Rationale B|Connector Base Rationale B]]
- [[_COMMUNITY_Connector Base Rationale C|Connector Base Rationale C]]
- [[_COMMUNITY_Connector Base Rationale D|Connector Base Rationale D]]
- [[_COMMUNITY_Action Base Rationale A|Action Base Rationale A]]
- [[_COMMUNITY_Action Base Rationale B|Action Base Rationale B]]

## God Nodes (most connected - your core abstractions)
1. `FakeGmailConnector` - 38 edges
2. `BaseConnector` - 30 edges
3. `NormalizedMessage` - 28 edges
4. `RawItem` - 27 edges
5. `rls_context()` - 26 edges
6. `run_sync()` - 25 edges
7. `StructureState` - 24 edges
8. `FakeCalendarConnector` - 22 edges
9. `Base` - 22 edges
10. `RawMessage` - 21 edges

## Surprising Connections (you probably didn't know these)
- `AsyncSession` --uses--> `NormalizedMessage`  [INFERRED]
  tests/integration/test_structure_graph.py → showup/connectors/normalizer.py
- `NormalizedMessage` --uses--> `NormalizedMessage`  [INFERRED]
  tests/integration/test_structure_graph.py → showup/connectors/normalizer.py
- `str` --uses--> `NormalizedMessage`  [INFERRED]
  tests/integration/test_structure_graph.py → showup/connectors/normalizer.py
- `AsyncSession` --uses--> `NormalizedMessage`  [INFERRED]
  tests/integration/test_structure_graph_real_llm.py → showup/connectors/normalizer.py
- `NormalizedMessage` --uses--> `NormalizedMessage`  [INFERRED]
  tests/integration/test_structure_graph_real_llm.py → showup/connectors/normalizer.py

## Communities (62 total, 11 thin omitted)

### Community 0 - "Connector Base Layer"
Cohesion: 0.07
Nodes (54): BaseConnector, BaseConnector, connector_type(), fetch(), A single unit of data from any connector.      The graph dispatches on *kind* —, Unified interface for all data source connectors.      Every connector returns a, RawEvent, RawItem (+46 more)

### Community 1 - "Structure Graph & LLM Tests"
Cohesion: 0.06
Nodes (60): Any, FakeStructureLLM, db(), load_fixture(), messages_from_fixture(), Integration tests: StructureGraph with real LLMs (Gemini / Ollama).  Tests are p, [LLM] decide() returns a StructureDecision with valid fields — no graph involved, [GRAPH] Real LLM classifies clear-cut scenarios correctly end-to-end. (+52 more)

### Community 2 - "Message Normalization & Sync"
Cohesion: 0.11
Nodes (36): NormalizedEvent, NormalizedMessage, _get_cursor(), Sync runner: orchestrates fetch → normalise → write for a single connector.  The, Insert a message row; skip silently if it already exists.      Returns True if a, Insert an event row; skip silently if it already exists.      Returns True if a, Pull from *connector*, normalise, and write to the DB.      Assumes:     - The s, Return the last-sync cursor, or the epoch if no cursor exists yet. (+28 more)

### Community 3 - "RLS & DB Integration Tests"
Cohesion: 0.11
Nodes (32): Set the RLS context for the duration of the block.      Every DB operation insid, rls_context(), db(), load_fixture(), messages_from_fixture(), Integration tests: StructureGraph organises ingested messages into threads + top, [FLOW] needs_reply → one topic created with the label from LLM decision., [FLOW] needs_reply → the synced message is linked in message_topics. (+24 more)

### Community 4 - "Alembic Migrations"
Cohesion: 0.13
Nodes (25): do_run_migrations(), run_async_migrations(), run_migrations_online(), Connection, DeclarativeBase, Action, AuditLog, Proposed and executed actions — written by ContextGraph, approved in SessionGrap (+17 more)

### Community 5 - "Getting Started Slides"
Cohesion: 0.06
Nodes (6): design, fill, font, InitLine, meta, palette

### Community 6 - "Action Framework"
Cohesion: 0.15
Nodes (19): ABC, ActionResult, ActionResult, BaseAction, execute(), Abstract interface for every executable action ShowUp can take., validate(), bool (+11 more)

### Community 7 - "Embedding Service"
Cohesion: 0.13
Nodes (19): float, embed_topic(), _random_vector(), Topic embedding service — generates vector(1536) for a topic label.  Stage 4: st, Generate a random Gaussian vector of dimension 1536., Format a float list as a PostgreSQL vector literal., Generate and persist an embedding for *topic_id*.      Uses ON CONFLICT DO NOTHI, _vector_to_pg() (+11 more)

### Community 8 - "ShowUp Eng Deck"
Cohesion: 0.11
Nodes (3): design, fill, meta

### Community 9 - "ShowUp Hebrew Deck"
Cohesion: 0.11
Nodes (3): design, fill, meta

### Community 10 - "Fake LLMs & Context Graph"
Cohesion: 0.14
Nodes (13): int, object, FakeContextLLM, FakeSessionLLM, Fake LLM implementations backed by fixture JSON files.  Each class is a determin, Stub for ContextGraph's LLM. Raises NotImplementedError until Stage 6., Stub for SessionGraph's LLM. Raises NotImplementedError until Stage 7., Path (+5 more)

### Community 11 - "Slide Package Dependencies"
Cohesion: 0.12
Nodes (16): dependencies, @open-slide/core, react, react-dom, devDependencies, @types/react, vite, name (+8 more)

### Community 12 - "Slide TypeScript Config"
Cohesion: 0.13
Nodes (14): compilerOptions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution, noEmit (+6 more)

### Community 13 - "Session Approve Fixtures"
Cohesion: 0.14
Nodes (13): description, expected_db_state, action_status, audit_event, expected_llm_decisions, action_category, topic_label, urgency_score (+5 more)

### Community 14 - "Session Skip Fixtures"
Cohesion: 0.14
Nodes (13): description, expected_db_state, action_status, audit_event, expected_llm_decisions, action_category, topic_label, urgency_score (+5 more)

### Community 15 - "Topic Deduplication Fixtures"
Cohesion: 0.14
Nodes (13): description, expected_db_state, action_status, actions_proposed, messages_in_topic, topics_created, expected_llm_decisions, action_category (+5 more)

### Community 16 - "FYI Action Fixtures"
Cohesion: 0.15
Nodes (12): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+4 more)

### Community 17 - "Multi-User Isolation Fixtures"
Cohesion: 0.15
Nodes (12): description, expected_db_state, cross_contamination, user_a_sees, user_b_sees, expected_llm_decisions, action_category, topic_label (+4 more)

### Community 18 - "Needs Delegation Fixtures"
Cohesion: 0.15
Nodes (12): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+4 more)

### Community 19 - "Needs Reply Fixtures"
Cohesion: 0.15
Nodes (12): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+4 more)

### Community 20 - "Needs Summary Fixtures"
Cohesion: 0.15
Nodes (12): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+4 more)

### Community 21 - "Unit Test Fixtures Loader"
Cohesion: 0.31
Nodes (10): Path, load(), Schema validation for all integration fixture files.  Parametrized over every .j, test_fixture__action_category_is_a_known_value(), test_fixture__input_events_have_required_fields(), test_fixture__input_messages_have_required_fields(), test_fixture__input_messages_have_unique_external_ids(), test_fixture__llm_decisions_have_required_fields() (+2 more)

### Community 22 - "Scheduler Jobs"
Cohesion: 0.20
Nodes (8): Scheduler job definitions.  Each job is an async function that APScheduler calls, Fetch new items from *connector_type* for *user_id* and write them to the DB., sync_user_connector(), Scheduler setup: create the APScheduler instance and register sync jobs.  Uses a, Register a 15-minute sync job for each connector type for *user_id*.      Called, register_sync_jobs(), str, str

### Community 23 - "Migration Integration Tests"
Cohesion: 0.22
Nodes (3): Integration test: verify the migration ran and all expected tables exist., User A's rows must be invisible to user B via RLS., test_multi_user_isolation()

### Community 24 - "Test Conftest"
Cohesion: 0.33
Nodes (3): db(), AsyncSession, Provide a test DB session that rolls back after each test.

### Community 25 - "Initial DB Migration"
Cohesion: 0.40
Nodes (4): str, _enable_rls(), Enable and force RLS on a table.      FORCE ensures RLS applies even when the DB, upgrade()

### Community 26 - "Claude Settings Local"
Cohesion: 0.50
Nodes (3): permissions, allow, deny

## Knowledge Gaps
- **146 isolated node(s):** `str`, `str`, `str`, `Path`, `int` (+141 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `FakeGmailConnector` connect `Connector Base Layer` to `Structure Graph & LLM Tests`, `Message Normalization & Sync`, `RLS & DB Integration Tests`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Why does `BaseConnector` connect `Connector Base Layer` to `Message Normalization & Sync`, `Action Framework`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Why does `NormalizedMessage` connect `Message Normalization & Sync` to `Connector Base Layer`, `Structure Graph & LLM Tests`, `RLS & DB Integration Tests`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `FakeGmailConnector` (e.g. with `BaseConnector` and `str`) actually correct?**
  _`FakeGmailConnector` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Are the 21 inferred relationships involving `BaseConnector` (e.g. with `SyncResult` and `NormalizedEvent`) actually correct?**
  _`BaseConnector` has 21 INFERRED edges - model-reasoned connections that need verification._
- **Are the 20 inferred relationships involving `NormalizedMessage` (e.g. with `RawEvent` and `RawItem`) actually correct?**
  _`NormalizedMessage` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Are the 15 inferred relationships involving `RawItem` (e.g. with `NormalizedEvent` and `NormalizedMessage`) actually correct?**
  _`RawItem` has 15 INFERRED edges - model-reasoned connections that need verification._