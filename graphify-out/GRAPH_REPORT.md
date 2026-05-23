# Graph Report - .  (2026-05-23)

## Corpus Check
- 114 files · ~50,363 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 711 nodes · 910 edges · 89 communities (58 shown, 31 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 38 edges (avg confidence: 0.77)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_System Architecture + Design|System Architecture + Design]]
- [[_COMMUNITY_Getting Started Slide Deck|Getting Started Slide Deck]]
- [[_COMMUNITY_DB Models + Alembic Migrations|DB Models + Alembic Migrations]]
- [[_COMMUNITY_Fixture needs_reply|Fixture: needs_reply]]
- [[_COMMUNITY_Fixture needs_summary|Fixture: needs_summary]]
- [[_COMMUNITY_Slides Agent Skills + Assets|Slides Agent Skills + Assets]]
- [[_COMMUNITY_Connector Interface + Raw Payloads|Connector Interface + Raw Payloads]]
- [[_COMMUNITY_Fixture fyi|Fixture: fyi]]
- [[_COMMUNITY_Fake Connectors + RawItem Routing|Fake Connectors + RawItem Routing]]
- [[_COMMUNITY_Sync Runner + Migration Schema|Sync Runner + Migration Schema]]
- [[_COMMUNITY_BaseAction + ActionResult|BaseAction + ActionResult]]
- [[_COMMUNITY_FakeCalendar + FakeGmail Stubs|FakeCalendar + FakeGmail Stubs]]
- [[_COMMUNITY_Fake LLM Stubs|Fake LLM Stubs]]
- [[_COMMUNITY_LLM + Action Interfaces|LLM + Action Interfaces]]
- [[_COMMUNITY_ShowUp English Slide Deck|ShowUp English Slide Deck]]
- [[_COMMUNITY_ShowUp Hebrew Slide Deck|ShowUp Hebrew Slide Deck]]
- [[_COMMUNITY_RLS Context + Ingestion Tests|RLS Context + Ingestion Tests]]
- [[_COMMUNITY_Slides Package Config|Slides Package Config]]
- [[_COMMUNITY_Connector Registry + Scheduler|Connector Registry + Scheduler]]
- [[_COMMUNITY_Scheduler Jobs + Registry|Scheduler Jobs + Registry]]
- [[_COMMUNITY_Module Cluster 20|Module Cluster 20]]
- [[_COMMUNITY_Module Cluster 21|Module Cluster 21]]
- [[_COMMUNITY_Module Cluster 22|Module Cluster 22]]
- [[_COMMUNITY_Module Cluster 23|Module Cluster 23]]
- [[_COMMUNITY_Module Cluster 24|Module Cluster 24]]
- [[_COMMUNITY_Module Cluster 25|Module Cluster 25]]
- [[_COMMUNITY_Module Cluster 26|Module Cluster 26]]
- [[_COMMUNITY_Module Cluster 27|Module Cluster 27]]
- [[_COMMUNITY_Module Cluster 28|Module Cluster 28]]
- [[_COMMUNITY_Module Cluster 29|Module Cluster 29]]
- [[_COMMUNITY_Module Cluster 30|Module Cluster 30]]
- [[_COMMUNITY_Module Cluster 31|Module Cluster 31]]
- [[_COMMUNITY_Module Cluster 32|Module Cluster 32]]
- [[_COMMUNITY_Module Cluster 33|Module Cluster 33]]
- [[_COMMUNITY_Module Cluster 34|Module Cluster 34]]
- [[_COMMUNITY_Module Cluster 36|Module Cluster 36]]
- [[_COMMUNITY_Module Cluster 37|Module Cluster 37]]
- [[_COMMUNITY_Module Cluster 38|Module Cluster 38]]
- [[_COMMUNITY_Module Cluster 39|Module Cluster 39]]
- [[_COMMUNITY_Module Cluster 40|Module Cluster 40]]
- [[_COMMUNITY_Module Cluster 41|Module Cluster 41]]
- [[_COMMUNITY_Module Cluster 42|Module Cluster 42]]
- [[_COMMUNITY_Module Cluster 43|Module Cluster 43]]
- [[_COMMUNITY_Module Cluster 46|Module Cluster 46]]
- [[_COMMUNITY_Module Cluster 47|Module Cluster 47]]
- [[_COMMUNITY_Module Cluster 48|Module Cluster 48]]
- [[_COMMUNITY_Module Cluster 49|Module Cluster 49]]
- [[_COMMUNITY_Module Cluster 62|Module Cluster 62]]
- [[_COMMUNITY_Module Cluster 63|Module Cluster 63]]
- [[_COMMUNITY_Module Cluster 71|Module Cluster 71]]
- [[_COMMUNITY_Module Cluster 72|Module Cluster 72]]
- [[_COMMUNITY_Module Cluster 73|Module Cluster 73]]
- [[_COMMUNITY_Module Cluster 74|Module Cluster 74]]
- [[_COMMUNITY_Module Cluster 75|Module Cluster 75]]
- [[_COMMUNITY_Module Cluster 76|Module Cluster 76]]
- [[_COMMUNITY_Module Cluster 77|Module Cluster 77]]
- [[_COMMUNITY_Module Cluster 78|Module Cluster 78]]
- [[_COMMUNITY_Module Cluster 79|Module Cluster 79]]
- [[_COMMUNITY_Module Cluster 80|Module Cluster 80]]
- [[_COMMUNITY_Module Cluster 81|Module Cluster 81]]
- [[_COMMUNITY_Module Cluster 82|Module Cluster 82]]
- [[_COMMUNITY_Module Cluster 83|Module Cluster 83]]
- [[_COMMUNITY_Module Cluster 84|Module Cluster 84]]
- [[_COMMUNITY_Module Cluster 85|Module Cluster 85]]
- [[_COMMUNITY_Module Cluster 86|Module Cluster 86]]
- [[_COMMUNITY_Module Cluster 87|Module Cluster 87]]
- [[_COMMUNITY_Module Cluster 88|Module Cluster 88]]

## God Nodes (most connected - your core abstractions)
1. `RawItem` - 22 edges
2. `FakeGmailConnector` - 22 edges
3. `Base` - 22 edges
4. `BaseConnector` - 19 edges
5. `normalize()` - 17 edges
6. `FakeCalendarConnector` - 17 edges
7. `run_sync()` - 16 edges
8. `RawMessage` - 16 edges
9. `rls_context()` - 15 edges
10. `RawEvent` - 14 edges

## Surprising Connections (you probably didn't know these)
- `normalize()` --calls--> `type`  [INFERRED]
  showup/connectors/normalizer.py → slides/package.json
- `run_sync() function` --accepts--> `BaseConnector abstract class`  [EXTRACTED]
  showup/connectors/sync_runner.py → .agents/plan/02_interfaces_and_fakes.md
- `API Layer (FastAPI)` --MANAGES_SCHEMA_VIA--> `Alembic Migrations`  [INFERRED]
  ARCHITECTURE.md → .agents/plan/01_foundation.md
- `BaseAction abstract class` --implemented_by--> `BaseAction`  [EXTRACTED]
  .agents/plan/02_interfaces_and_fakes.md → showup/actions/base.py
- `ActionResult dataclass` --implemented_by--> `ActionResult`  [EXTRACTED]
  .agents/plan/02_interfaces_and_fakes.md → showup/actions/base.py

## Hyperedges (group relationships)
- **Three Agent Graphs of ShowUp** — architecture_structuregraph, architecture_contextgraph, architecture_sessiongraph [EXTRACTED 1.00]
- **MVP Deployment Stack** — architecture_supabase, architecture_flyio, architecture_postgresql, architecture_pgvector [EXTRACTED 1.00]
- **Personal Context Schema Tables** — architecture_contacts_table, architecture_topic_state_table, architecture_user_profile_table [EXTRACTED 1.00]
- **Fake-First Build Pipeline** — architecture_fakegmailconnector, architecture_fakellm, architecture_fake_first_principle, architecture_fixture_scenarios [EXTRACTED 1.00]
- **All tables with Row Level Security enforced** — versions_001_table_connector_credentials, versions_001_table_sync_state, versions_001_table_messages, versions_001_table_events, versions_001_table_contacts, versions_001_table_topics, versions_001_table_topic_embeddings, versions_001_table_topic_state, versions_001_table_user_profile, versions_001_table_actions, versions_001_table_audit_log [EXTRACTED 1.00]
- **Fake-first build components (Stage 2)** — plan_02_interfaces_and_fakes_fake_gmail_connector, plan_02_interfaces_and_fakes_fake_calendar_connector, plan_02_interfaces_and_fakes_fake_structure_llm, plan_02_interfaces_and_fakes_fake_context_llm, plan_02_interfaces_and_fakes_fake_session_llm, plan_02_interfaces_and_fakes_fixture_library [EXTRACTED 1.00]
- **Connector data pipeline: BaseConnector -> RawItem -> normalize() -> NormalizedItem -> DB model** — connectors_base_baseconnector, connectors_base_rawitem, connectors_normalizer_normalize, connectors_normalizer_normalizeditem, models_message_message, models_message_event [INFERRED 0.95]
- **RLS enforcement: rls_context sets app.current_user_id, used by sync_user_connector in every DB transaction** — db_rls_rls_context, scheduler_jobs_sync_user_connector, db_session_asyncsessionlocal, models_user_user [EXTRACTED 1.00]
- **All ORM models sharing DeclarativeBase** — models_base_base, models_user_user, models_user_connectorcredential, models_user_syncstate, models_message_message, models_message_event, models_action_action, models_action_auditlog, models_action_userprofile, models_topic_topic, models_topic_messagetopic, models_topic_topicembedding, models_topic_topicstate, models_contact_contact [EXTRACTED 1.00]
- **Fake-first build: FakeGmailConnector + FakeCalendarConnector provide fixture-driven test data before real connectors ship** — stubs_fake_gmail_fakegmailconnector, stubs_fake_calendar_fakecalendarconnector, connectors_base_baseconnector [EXTRACTED 1.00]
- **open-slide agent skill set** — slides_skill_apply_comments, slides_skill_create_slide, slides_skill_create_theme, slides_skill_current_slide, slides_skill_slide_authoring [EXTRACTED 1.00]
- **Integration Migration Test Suite** — integration_test_migrations_all_tables_exist, integration_test_migrations_pgvector_installed, integration_test_migrations_vector_column, integration_test_migrations_rls_enabled, integration_test_migrations_multi_user_isolation [EXTRACTED 1.00]
- **Integration Ingestion Test Suite** — integration_test_ingestion_gmail_messages_written, integration_test_ingestion_calendar_events_written, integration_test_ingestion_idempotent_resync, integration_test_ingestion_cursor_written, integration_test_ingestion_multi_user_isolation [EXTRACTED 1.00]
- **Unit Normalizer Test Suite** — unit_test_normalizer_rawmessage_all_fields, unit_test_normalizer_rawmessage_optional_none, unit_test_normalizer_connector_type_from_source, unit_test_normalizer_rawevent_all_fields, unit_test_normalizer_rawevent_optional_none, unit_test_normalizer_idempotent [EXTRACTED 1.00]
- **Unit Actions Test Suite** — unit_test_actions_baseaction_abstract, unit_test_actions_subclass_must_implement, unit_test_actions_result_success, unit_test_actions_result_failure, unit_test_actions_validate_true, unit_test_actions_validate_false, unit_test_actions_execute_success, unit_test_actions_execute_failure [EXTRACTED 1.00]
- **Three-Agent Pipeline** — showup_eng_index_structuregraph_agent, showup_eng_index_contextgraph_agent, showup_eng_index_sessiongraph_agent [EXTRACTED 1.00]
- **Build Strategy Phases** — showup_eng_index_fake_pipeline_phase, showup_eng_index_real_llms_phase, showup_eng_index_real_connectors_phase [EXTRACTED 1.00]
- **Getting-Started Slide Assets (SVGs)** — getting_started_zeabur_svg, getting_started_openai_svg, getting_started_opencode_svg, getting_started_vercel_svg [EXTRACTED 1.00]
- **RLS unit tests: set_user_id + reject_invalid_uuid together enforce RLS contract** — unit_test_rls_test_rls_context_sets_user_id, unit_test_rls_test_rls_context_rejects_invalid_uuid, db_rls_rls_context [EXTRACTED 1.00]
- **Fake LLM stub tests confirm Stage 6/7 placeholders raise NotImplementedError** — unit_test_fake_llms_test_fake_context_llm_summarise, unit_test_fake_llms_test_fake_context_llm_score_urgency, unit_test_fake_llms_test_fake_session_llm_draft_reply, agents_shared_fake_llms_fakecontextllm, agents_shared_fake_llms_fakesessionllm [EXTRACTED 1.00]
- **Kind separation invariant: Gmail produces only messages, Calendar produces only events** — unit_test_connectors_test_fake_gmail_no_event_items, unit_test_connectors_test_fake_calendar_no_message_items, concept_rawitem_kind_routing, connectors_stubs_fake_gmail_fakegmailconnector, connectors_stubs_fake_calendar_fakecalendarconnector [EXTRACTED 1.00]

## Communities (89 total, 31 thin omitted)

### Community 0 - "System Architecture + Design"
Cohesion: 0.06
Nodes (48): Action Categories (needs_reply, needs_summary, needs_delegation, fyi), Agent Layer, Alembic Migrations, API Layer (FastAPI), audit_log table (insert-only), BaseAction Interface, Chainlit UI, contacts table (+40 more)

### Community 1 - "Getting Started Slide Deck"
Cohesion: 0.05
Nodes (11): design, fill, font, InitLine, Inspect(), meta, palette, Integration test: verify the migration ran and all expected tables exist. (+3 more)

### Community 2 - "DB Models + Alembic Migrations"
Cohesion: 0.15
Nodes (23): run_async_migrations(), run_migrations_online(), DeclarativeBase, Action, AuditLog, Proposed and executed actions — written by ContextGraph, approved in SessionGrap, Insert-only audit trail — every action state change recorded here., Per-user profile inferred from behaviour — one row per user. (+15 more)

### Community 3 - "Fixture: needs_reply"
Cohesion: 0.06
Nodes (29): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+21 more)

### Community 4 - "Fixture: needs_summary"
Cohesion: 0.06
Nodes (31): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+23 more)

### Community 5 - "Slides Agent Skills + Assets"
Cohesion: 0.10
Nodes (31): open-slide Agent Guide (AGENTS.md), claude.svg asset, cloudflare.svg asset, gemini.svg asset, open-slide Claude Guide (CLAUDE.md), slides/.folders.json, getting-started DesignSystem tokens, getting-started slide (+23 more)

### Community 6 - "Connector Interface + Raw Payloads"
Cohesion: 0.15
Nodes (19): A single unit of data from any connector.      The graph dispatches on *kind* —, RawEvent, RawItem, RawItemKind (Literal union), RawMessage, RawPayload (union type), normalize(), NormalizedEvent (+11 more)

### Community 7 - "Fixture: fyi"
Cohesion: 0.07
Nodes (25): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+17 more)

### Community 8 - "Fake Connectors + RawItem Routing"
Cohesion: 0.12
Nodes (25): Known action categories: needs_reply, needs_summary, needs_delegation, fyi, RawItem kind-based routing (message vs event), BaseConnector, Unified interface for all data source connectors.      Every connector returns a, FakeCalendarConnector (showup.connectors.stubs.fake_calendar), FakeGmailConnector (showup.connectors.stubs.fake_gmail), tests/integration/fixtures/ (JSON fixture directory), tests/unit/test_connectors.py (+17 more)

### Community 9 - "Sync Runner + Migration Schema"
Cohesion: 0.15
Nodes (21): Alembic async migration runner, run_sync() function, SyncResult dataclass, Initial schema migration (001), Row Level Security policy (user_isolation), showup_app database role (non-superuser), DB table: actions, DB table: audit_log (insert-only) (+13 more)

### Community 10 - "BaseAction + ActionResult"
Cohesion: 0.17
Nodes (14): ABC, ActionResult, BaseAction, Abstract interface for every executable action ShowUp can take., FakeSendReplyAction, Unit tests for BaseAction contract and ActionResult behaviour.  Run with -s to s, Minimal concrete action used only in these tests., test_action_result__failure_state__carries_error_detail() (+6 more)

### Community 11 - "FakeCalendar + FakeGmail Stubs"
Cohesion: 0.15
Nodes (12): FakeCalendarConnector, Returns RawItem(kind='event') records from a fixture JSON file., FakeGmailConnector, Returns RawItem(kind='message') records from a fixture JSON file., load_fixture(), Connector interface contract and fake connector behaviour tests.  Per-scenario a, test_fake_calendar_connector__fetch__never_returns_message_items(), test_fake_calendar_connector__fetch__returns_raw_items_matching_fixture_events() (+4 more)

### Community 12 - "Fake LLM Stubs"
Cohesion: 0.13
Nodes (13): FakeContextLLM, FakeSessionLLM, FakeStructureLLM, Fake LLM implementations backed by fixture JSON files.  Each class is a determin, Returns the hardcoded StructureDecision from the scenario fixture.      Used by, Return the fixture decision regardless of message content., Stub for ContextGraph's LLM. Raises NotImplementedError until Stage 6., Stub for SessionGraph's LLM. Raises NotImplementedError until Stage 7. (+5 more)

### Community 13 - "LLM + Action Interfaces"
Cohesion: 0.18
Nodes (19): ActionResult, BaseAction, FakeContextLLM, FakeSessionLLM, FakeStructureLLM, StructureDecision dataclass, ActionResult dataclass, BaseAction abstract class (+11 more)

### Community 14 - "ShowUp English Slide Deck"
Cohesion: 0.11
Nodes (3): design, fill, meta

### Community 15 - "ShowUp Hebrew Slide Deck"
Cohesion: 0.11
Nodes (3): design, fill, meta

### Community 16 - "RLS Context + Ingestion Tests"
Cohesion: 0.17
Nodes (16): Set the RLS context for the duration of the block.      Every DB operation insid, rls_context(), db(), load_fixture(), Integration tests: ingestion pipeline writes fixture data to the DB.  Exercises, [FLOW] FakeCalendarConnector → run_sync → events table, [FLOW] Syncing the same fixture twice → exactly the same rows, no duplicates, [FLOW] After sync, sync_state.cursor is set for (user_id, connector_type) (+8 more)

### Community 17 - "Slides Package Config"
Cohesion: 0.11
Nodes (17): dependencies, @open-slide/core, react, react-dom, devDependencies, @types/react, @types/react-dom, vite (+9 more)

### Community 18 - "Connector Registry + Scheduler"
Cohesion: 0.13
Nodes (17): APScheduler, BaseConnector Interface, Body Storage Strategy (preview vs full), CalendarConnector, ConnectorRegistry, Fernet Token Encryption, GmailConnector, Ingestion Layer (+9 more)

### Community 19 - "Scheduler Jobs + Registry"
Cohesion: 0.15
Nodes (12): get_connector_class(), Connector registry: maps connector_type string → connector class.  The scheduler, Return the connector class for *connector_type*.      Raises KeyError for unknow, Return all registered connector type names., registered_types(), Scheduler job definitions.  Each job is an async function that APScheduler calls, Fetch new items from *connector_type* for *user_id* and write them to the DB., sync_user_connector() (+4 more)

### Community 20 - "Module Cluster 20"
Cohesion: 0.13
Nodes (14): compilerOptions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution, noEmit (+6 more)

### Community 21 - "Module Cluster 21"
Cohesion: 0.14
Nodes (13): description, expected_db_state, action_status, actions_proposed, messages_in_topic, topics_created, expected_llm_decisions, action_category (+5 more)

### Community 22 - "Module Cluster 22"
Cohesion: 0.14
Nodes (13): description, expected_db_state, cross_contamination, user_a_sees, user_b_sees, expected_llm_decisions, action_category, topic_label (+5 more)

### Community 23 - "Module Cluster 23"
Cohesion: 0.22
Nodes (12): _get_cursor(), Sync runner: orchestrates fetch → normalise → write for a single connector.  The, Insert a message row; skip silently if it already exists.      Returns True if a, Insert an event row; skip silently if it already exists.      Returns True if a, Pull from *connector*, normalise, and write to the DB.      Assumes:     - The s, Return the last-sync cursor, or the epoch if no cursor exists yet., Upsert the cursor for (user_id, connector_type)., run_sync() (+4 more)

### Community 24 - "Module Cluster 24"
Cohesion: 0.15
Nodes (12): description, expected_db_state, action_status, actions_proposed, topics_created, expected_llm_decisions, action_category, topic_label (+4 more)

### Community 25 - "Module Cluster 25"
Cohesion: 0.36
Nodes (9): load(), Schema validation for all integration fixture files.  Parametrized over every .j, test_fixture__action_category_is_a_known_value(), test_fixture__input_events_have_required_fields(), test_fixture__input_messages_have_required_fields(), test_fixture__input_messages_have_unique_external_ids(), test_fixture__llm_decisions_have_required_fields(), test_fixture__top_level_required_fields_present() (+1 more)

### Community 26 - "Module Cluster 26"
Cohesion: 0.25
Nodes (8): SET LOCAL app.current_user_id RLS enforcement pattern, UUID injection guard in rls_context, tests/unit/test_rls.py, Unit tests for the RLS context manager — no DB required., rls_context must SET LOCAL app.current_user_id before yielding., rls_context must raise ValueError for non-UUID strings (injection guard)., test_rls_context_rejects_invalid_uuid(), test_rls_context_sets_user_id()

### Community 27 - "Module Cluster 27"
Cohesion: 0.25
Nodes (8): normalize(), NormalizedEvent, NormalizedMessage, RawEvent, Test: RawEvent all fields mapped, RawItem, RawMessage, Test: RawMessage all fields mapped

### Community 28 - "Module Cluster 28"
Cohesion: 0.29
Nodes (7): BaseAction, Test: BaseAction cannot be instantiated directly, Test: execute() returns failure on invalid payload, Test: execute() returns success on valid payload, FakeSendReplyAction, Test: validate() returns False on missing field, Test: validate() returns True on complete payload

### Community 29 - "Module Cluster 29"
Cohesion: 0.40
Nodes (6): FakeContextLLM (showup.agents.shared.fake_llms), FakeSessionLLM (showup.agents.shared.fake_llms), tests/unit/test_fake_llms.py, test_fake_context_llm__score_urgency__raises_not_implemented_until_stage_6, test_fake_context_llm__summarise__raises_not_implemented_until_stage_6, test_fake_session_llm__draft_reply__raises_not_implemented_until_stage_7

### Community 30 - "Module Cluster 30"
Cohesion: 0.50
Nodes (3): _enable_rls(), Enable and force RLS on a table.      FORCE ensures RLS applies even when the DB, upgrade()

### Community 32 - "Module Cluster 32"
Cohesion: 0.50
Nodes (3): permissions, allow, deny

### Community 33 - "Module Cluster 33"
Cohesion: 0.50
Nodes (4): anthropic_api_key config field, Google OAuth2 config, LangSmith tracing config, Settings (pydantic-settings)

### Community 34 - "Module Cluster 34"
Cohesion: 0.50
Nodes (3): AsyncSessionLocal (async_sessionmaker), SQLAlchemy async engine (create_async_engine), get_db()

### Community 36 - "Module Cluster 36"
Cohesion: 0.67
Nodes (3): Modal (serverless Python), Upstash Redis, Stage 15: Scale

### Community 39 - "Module Cluster 39"
Cohesion: 0.67
Nodes (3): ActionResult, Test: ActionResult failure state carries error detail, Test: ActionResult success state carries detail

## Knowledge Gaps
- **228 isolated node(s):** `description`, `input_messages`, `input_events`, `proposed_actions`, `topic_label` (+223 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BaseConnector` connect `Fake Connectors + RawItem Routing` to `DB Models + Alembic Migrations`, `Connector Interface + Raw Payloads`, `BaseAction + ActionResult`, `FakeCalendar + FakeGmail Stubs`, `Scheduler Jobs + Registry`, `Module Cluster 23`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Why does `normalize()` connect `Connector Interface + Raw Payloads` to `Slides Package Config`, `Module Cluster 23`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Why does `FakeGmailConnector` connect `FakeCalendar + FakeGmail Stubs` to `DB Models + Alembic Migrations`, `Connector Interface + Raw Payloads`, `Fake Connectors + RawItem Routing`, `RLS Context + Ingestion Tests`, `Scheduler Jobs + Registry`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `RawItem` (e.g. with `NormalizedMessage` and `NormalizedEvent`) actually correct?**
  _`RawItem` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 2 inferred relationships involving `FakeGmailConnector` (e.g. with `Message` and `SyncState`) actually correct?**
  _`FakeGmailConnector` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `BaseConnector` (e.g. with `SyncResult` and `sync_user_connector()`) actually correct?**
  _`BaseConnector` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Connector registry: maps connector_type string → connector class.  The scheduler`, `Return the connector class for *connector_type*.      Raises KeyError for unknow`, `Return all registered connector type names.` to the rest of the system?**
  _287 weakly-connected nodes found - possible documentation gaps or missing edges._