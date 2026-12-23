# Technical Requirements

## Confirmed core
- Provide a React-based mobile client for submitting project ideas as text or voice.
- Provide an AI-driven Python FastAPI backend.
- Search public GitHub repositories for similar implementations.
- Periodically ingest repository data and index it in Milvus for semantic search at substantial scale.
- Combine Milvus retrieval with GitHub Search API results for hybrid discovery.
- Return repository matches to the mobile client.

## Proposed boundaries
- Keep HTTP handling, search orchestration, external integrations, and ingestion scheduling separate.
- Run periodic ingestion as a worker separate from API request handling.
- Centralize backend configuration in backend/app/core; keep sensitive values in environment variables.
- Preserve repository provenance and ingestion timestamps; define update, deletion, deduplication, and retry behavior during detailed design.
- Treat embedding-model selection, versioning, index schema, and ranking as explicit design decisions.

## Decisions still required
- React Native with Expo selected and implemented for the branding foundation; supported release OS versions remain to be specified.
- Hosting and budget constraints. Embeddings (E5, local), speech (Deepgram) and LLM (Ollama, then Workers AI) providers are decided; see the voice requirements below.
- Corpus selection and whether to index metadata, README content, documentation, or source code.
- Ingestion cadence, scale targets, retention, storage beyond vectors, and GitHub API budget.
- Similarity criteria, ranking, result explanations, latency targets, and measurable relevance evaluation.
- Accessibility and deployment requirements,  Voice privacy and retention are confirmed below; GitHub-only authentication is confirmed below.

This document records initial requirements, not a finalized implementation contract. No multi-agent architecture is currently required.

## Voice assistant (agreed 2026-11-05)

- Hold-to-talk voice input: the clip is uploaded over HTTPS to the backend, transcribed by Deepgram and shown as an editable transcript before search. WebSocket streaming only if measured latency needs it; no WebRTC.
- The result list always comes from the hybrid search route and appears first. An LLM may tidy the query and writes a summary of only the listed results; a summary naming any other repository is rejected. Voice, LLM or TTS failures fall back to text search.
- Spoken summaries use Deepgram text to speech when voice output is on; the list shows either way.
- LLMs are switchable settings profiles behind one OpenAI-compatible client: Ollama locally, then Cloudflare Workers AI open models up to about 30B. No frontier model. A profile becomes the default only after the shared eval set.
- No audio, transcript, idea or summary is stored or logged (confirmed in code: they exist only in request memory). Provider keys stay on the backend. Microphone permission and a Deepgram processing notice are required, with a full text-only path.
- UX: a Home/Profile bottom bar with settings on Profile; "Read summaries aloud" in Profile › Voice, on for voice searches only, never while a screen reader runs; a visible mic button; a one-time voice explainer before the microphone prompt and a "How voice works" page ([docs/VOICE_UX.md](docs/VOICE_UX.md)).
- Design: [docs/VOICE_ASSISTANT_ARCHITECTURE.md](docs/VOICE_ASSISTANT_ARCHITECTURE.md). Tasks: [execution-plans/voice-assistant](execution-plans/voice-assistant/README.md).

## Confirmed visual requirements

- Use Bracket Navigator for the app icon and as the shared animated in-app loading indicator.
- Support dark and light appearances and system appearance preference.
- Loading indicators must respect Reduce Motion and expose accessible loading status.
- Detailed animation, export, and platform rules are recorded in docs/BRANDING.md.

## Mobile architecture

Follow Bulletproof React feature-based organization, adapted for Expo / React Native: compose at the app layer, keep feature-specific code in features, and share independent components, hooks, libraries and centralized configuration.

## GitHub-only authentication

- One signup/login action after launch; valid sessions skip sign-in.
- GitHub OAuth without private-repository permission; stable GitHub ID identifies accounts.
- Separate app sessions; encrypted GitHub credentials backend-side for future user-scoped search.
- State, provider/app PKCE, expiring one-use handoff, revocation and secure native storage.
- Persistent IP quotas, bounded safe retries, provider timeouts and payload limits.
- Backend tests before implementation, mobile tests before implementation, automated real-HTTP cross-layer verification.
- Live GitHub/device checks require OAuth registration and native development builds. See docs/AUTHENTICATION.md.

## Quality phase requirements

- Free open-source tools; no manually supplied scanner keys, paid subscriptions or plan/budget upgrades.
- Unit/integration/E2E tests, measurable coverage gates, lint/type/format checks, SAST, dependency auditing and redacted full-history secret scanning.
- Failed/skipped/cancelled jobs and scanner errors must fail the quality gate. Exceptions must be exact and expiring.
- Agent self-review of the exact head is mandatory before a workflow-controlled merge; repository restrictions must still apply.
- Sanitized local crash capture and retry, with centralized/native crash reporting deferred until deployment is defined.
- Bounded/cached jobs and minimal report retention; hosted runner quotas are not unlimited.

Discovery API integration now exposes account-scoped app favourites and GitHub public repository details. Standalone keyword search controls and their contract tests are implemented and verified locally. Review, CI and delivery evidence is recorded in [PR #10](https://github.com/SumukhaK/open-source-projectFinder/pull/10). Milvus semantic matching is implemented and combined with GitHub search in one ranked list (hybrid search merged; ranking version `keyword-first-v1`). Optional details must be omitted when GitHub supplies no data.

## Standalone GitHub search improvements

> Retired: the keyword-only `POST /projects/search` route these requirements describe was removed in the December 2026 cleanup because no client used it. The keyword normalization rules below still apply to the hybrid keyword branch (`app.services.keyword_query`); the paging, sort and response-shape rules are historical.

- Preserve ordinary `idea` normalization, the existing response fields and public-only/unarchived repository scope. Keyword extraction keeps letters, digits and combining marks of any script, so non-ASCII ideas are searchable instead of rejected or split mid-word.
- Optional `per_page` accepts 1-100 and falls back to centralized `Settings.search_page_size` when omitted or null. Explicit sorts are `stars`, `forks` and `updated`; omitted or null sort uses best match. Sorting uses `desc` by default or explicit `asc`; an order supplied without a sort has no upstream effect. Response metadata reports the effective page size and sorting, including descending best match.
- Preserve pages 1-50 and reject a page whose starting offset, calculated with the effective page size, is at least 1,000. Allow a partial final page starting within that window.
- Retained keyword text, including spaces but excluding qualifiers, must fit the 256-character limit. Validate raw idea length separately at 1,000 characters. Reject invalid requests before provider calls and preserve explicit provider failures and incomplete-result metadata.
- Search reads use a separate centralized 1 MiB response budget, configurable between 1 KiB and 2 MiB, while other GitHub reads keep the 512 KiB default. Reject over-budget responses and preserve bounded timeouts/retries. Provider rate limits return 503 with `Retry-After` when GitHub supplies (or requires) a wait.
- Verify actual outbound parameters and response values, configured defaults, exact boundaries, compatibility, authentication, throttling, body limits, defensive public filtering and search response budgets. Delivery requires the full backend suite, coverage gates, review of the exact PR commit and all required repository checks.
- Advanced qualifiers/quoted phrases and Boolean expressions are later phases requiring an explicit input contract. Semantic search and combining retrieval results are implemented.

T01 feasibility uses pinned Milvus2.6.26 / PyMilvus2.6.17 and 1k synthetic384-dimensional normalized vectors. CPU and real GPU 1k proofs passed on driver 617.42; host/archive capacity at the current corpus is measured and 10k capacity remains open; T03 now records a WAL-fixed worker runtime and catalogue verification, merged via PR #18. A WAL-fixed worker is required before T03 WAL use, not T01 review. See [evidence](execution-plans/hybrid-search/T01_EVIDENCE.md). The archive is live (T09-T27 merged) and the hybrid route is the normal search flow; capacity at the current 204-repository corpus is measured and the owner approved the D8 bound on 2026-11-15 (hybrid p95 ≤ 7 s at concurrency 1, measured 6.6 s), while 10k capacity remains open ([T28 evidence](execution-plans/hybrid-search/T28_EVIDENCE.md)).


## Isolated archive catalogue (T03, merged)

- Auth and archive remain separate databases; ordinary API startup does not initialize the catalogue. Reject equal/aliased paths and overlapping SQLite sidecars before file creation.
- Central archive DB/content paths and a bounded 1-30000 ms lock timeout; no direct environment reads in the store. Private Linux directory/file permissions and linked-SQLite WAL-reset fix required for every connection.
- Versioned atomic migrations preserve stable numeric repository IDs, document revisions and chunk IDs; enforce primary/foreign keys, revision/vector state values and unique chunk ordinals. Refuse unrelated databases or a newer schema; never reset or downgrade.
- Short explicit transactions commit/roll back and close; real WSL evidence covers reader snapshots, concurrent commits, truncate checkpoint, reopen and integrity. No raw-content acquisition, embeddings, vector publication or user-query storage in T03. See [evidence](execution-plans/hybrid-search/T03_EVIDENCE.md).

## Deterministic archive preparation (T05, merged)

- Prepare bounded metadata and decoded README bytes without network, execution or persistence; missing/invalid/oversized README retains a metadata overview with explicit status.
- Normalize Markdown/Unicode deterministically, discard HTML/images/navigation, deduplicate section bodies and record source/parser/token/chunk clipping.
- Use T02's pinned tokenizer to verify at most 400 content tokens, 512 final prefixed/titled tokens and eight chunks; metadata description/topics/language affect semantic identity while stars do not.
- Bind stable chunk IDs to numeric repository identity, semantic revision and ordinal; algorithm/model changes invalidate hashes. No schema/publication/ingestion work in this slice. [Evidence](execution-plans/hybrid-search/T05_EVIDENCE.md).

## Raw content and provenance (T06, merged)

- Persist only bounded, private, content-addressed raw README bytes and canonical normalized JSON; reject traversal, absolute paths, symlink escapes and non-regular targets. POSIX roots/shards are 0700 and files 0600.
- Store revision identity (`semantic_hash`), Git file blob SHA, optional resolved commit SHA, source endpoint, ETag/Last-Modified, byte count, truncation and preparation/model versions in schema v2. Never conflate the blob SHA with a commit or branch ref.
- Write files through a temporary file plus atomic replace before the catalogue insert; on database failure remove newly created files so no active row references missing content. Identical replay is idempotent and repairs missing files; differing provenance is refused.
- Reject mismatched repository IDs and SHAs, absent required provenance, oversized content and a missing write transaction. Absent README content stores normalized metadata with explicit status and no raw/blob reference.
- No chunks, embeddings, vector publication, user-query storage, object store, clone or live ingestion. Files must be rebuildable without Milvus. [Evidence](execution-plans/hybrid-search/T06_EVIDENCE.md).

## Minimal Milvus adapter (T07, merged)

- Select an explicit local GPU_CAGRA or CPU HNSW profile using the existing pinned server/SDK; use normalized 384-dimensional IP vectors and the pinned E5 manifest. Do not silently fall back.
- Use one generation-bound collection, stable SHA256 chunk/revision keys, numeric repository IDs and bounded UTF-8 scalar fields; disable dynamic fields. Refuse incompatible schema, dimensions, generation, metric or a collection alias.
- Bound every batch to at most 64 chunks/IDs and each search to 1-1000 hits. Use typed parameterized language/license/activity/repository filters. Reject incomplete upserts and verify complete rows with Strong read-back before a later publisher may activate them.
- Keep raw text outside Milvus and transient query vectors out of logs/storage. Sanitize SDK diagnostics. This adapter does not implement publication, visibility validation, ingestion, scheduling or the hybrid API. [Evidence](execution-plans/hybrid-search/T07_EVIDENCE.md).
