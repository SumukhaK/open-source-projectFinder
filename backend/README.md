# RepoRadar backend

## Dependency security maintenance

The Python lock pins the published security fixes in certifi 2026.10.19, filelock 4.2.1, opentelemetry-api 1.45.1 and setuptools 84.1.0. Regenerate it from the tested isolated environment; do not upgrade the whole dependency tree to resolve one advisory.

Mobile scopes a Zod 4.6.6 override to Expo CLI while that CLI declares Zod 3. Regression tests resolve the CLI's actual validator and exercise its plugin metadata/output and MCP command schemas. They prove bounded oversized arrays reject before parsing every element; this does not claim unbounded arrays have a universal memory cap. Recheck the override and those compatibility tests on Expo upgrades, and remove it when the upstream dependency supports a patched version directly. No new audit exception or weaker gate is part of this fix. The existing node-forge 1.4.0 exception still requires review before its 2026-11-01 expiry.

Primary sources: [certifi advisory](https://github.com/certifi/python-certifi/security/advisories/GHSA-6q48-6c7w-9gw2), [filelock release](https://github.com/tox-dev/filelock/releases/tag/4.2.1), [OpenTelemetry advisory](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-xcq7-p3pf-p88h), [setuptools advisory](https://github.com/advisories/GHSA-xmj3-9gf7-h52w), [Zod advisory](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) and [Zod 3 maintenance discussion](https://github.com/colinhacks/zod/issues/6653).

FastAPI GitHub signup/login, persistent rate limits, encrypted provider credentials and revocable app sessions, plus authenticated public GitHub keyword search, repository details and app-local favourites. Hybrid-search building blocks in this tree: a CPU embedding adapter, a local Milvus adapter, an archive catalogue, source eligibility, keyword candidates, rank fusion, a bounded orchestration service, bounded fused-snapshot cursors (T14 merged as `5d1b404`) and the versioned hybrid API (T15 merged as `f5da7c7`). The legacy `/projects/search` contract is unchanged; see [T15 evidence](../execution-plans/hybrid-search/T15_EVIDENCE.md).

## Setup

### V1a voice transcription (backend only)

`POST /v1/voice/transcribe` uses the existing app bearer session. Set the server-only `DEEPGRAM_API_KEY` in the ignored backend `.env`; an empty key returns `503 VOICE_UNAVAILABLE` with `retryable: true`. No key is shipped to mobile. The endpoint does not search or use an LLM. Mobile recording/UI is V1b (not yet built); it should record AAC/M4A.

Send the recording as the raw request body over the deployment's HTTPS endpoint, not multipart, JSON, a URL or base64. Accepted types: `audio/wav`, `audio/mp4`, `audio/m4a`, `audio/aac`. Expo's AAC/M4A bytes are forwarded unchanged with their content type and capped at 1 MiB (`VOICE_MAX_COMPRESSED_BYTES`). Compressed duration must be a finite positive number in Deepgram's `metadata.duration`; over 30.5 seconds is `413 VOICE_TOO_LONG` (30-second recording limit plus 0.5-second tolerance). Missing/invalid metadata fails closed. This duration check happens **after provider processing**, so rejected overlong compressed audio can incur provider usage.

The WAV path is unchanged: uncompressed 16-bit PCM, one or two channels, 8–48 kHz, at most 30 seconds inclusive and 4 MiB. Python's WAV reader checks available frames and rebuilds only verified PCM, excluding arbitrary metadata and extra data. No decoder dependency or temporary upload file is needed.

Success returns `{"transcript":"…","duration_seconds":1.0,"latency_ms":120.0}`. Transcript length is 2–1000 characters after trimming and must still be shown/editable before the existing search starts. `latency_ms` is server-side time only: it measures upload/validation/provider time, **not** release-to-transcript device latency. Errors use `detail: {code, message, retryable}`: authentication 401; invalid WAV 400; size/duration 413; unsupported media 415; no usable speech 422; rate limit 429 (with Retry-After); unavailable/busy/provider failure 503; deadline 504. Provider messages and credentials never pass through. Text search remains independent.

Limits live in central settings: `VOICE_MAX_BYTES` (default/cap 4194304), `VOICE_MAX_SECONDS` (default/cap 30), `VOICE_TIMEOUT` (15 seconds, maximum 30, covers upload plus provider), `VOICE_MAX_CONCURRENT` (2 per API process, cap 4), and `DEEPGRAM_MODEL` (`nova-3`). Voice shares the existing discovery IP throttle, with a separate voice concurrency bound; multi-process deployments multiply that bound. There are no automatic retries or redirects. Provider JSON is bounded to 64 KiB and compressed provider responses are refused. Deepgram is called at a fixed HTTPS origin with `mip_opt_out=true`.

Audio/transcripts exist only in request memory and are not written to the catalogue, auth DB, cache, files or application logs. Voice logs contain only bytes, duration and latency. Keep request/response-body capture disabled in proxies/APM as well. [Deepgram's data policy](https://developers.deepgram.com/trust-security/your-data) documents retention opt-out and remaining usage metadata; see the [pre-recorded API contract](https://developers.deepgram.com/reference/speech-to-text/listen-pre-recorded). Opt-out can affect provider pricing. No billing/account settings are changed by this code.

All automated voice tests use fake HTTP and an explicitly empty default key, independent of environment secrets. Provider/device acceptance limits are recorded in [V1a evidence](../execution-plans/voice-assistant/V1a_EVIDENCE.md). Rollback: revert V1a and remove its environment settings; no migration or stored audio needs cleanup.

Use Python 3.11. From this directory:

```sh
python -m venv .venv
# Activate .venv using the command for your shell.
python -m pip install -r requirements.lock.txt
```

Copy `.env.example` to the ignored `.env`. Register a GitHub OAuth app with your backend URL as its authorization callback (locally `http://localhost:8000/auth/github/callback`). Set `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` locally. Generate a Fernet key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` and save it as `TOKEN_ENCRYPTION_KEY`. Keep this key stable, private and backed up: changing it prevents decryption of stored provider credentials. Never paste secrets into issues or chat.

Run:

```sh
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
python -m pytest tests -q
ruff check .
ruff format --check .
```

Configure HTTPS and a reachable callback for device testing/deployment. Bind to the required interface deliberately. Behind a proxy, allow only explicitly trusted proxy addresses; never accept arbitrary forwarded client IPs. Disable/redact auth query strings in proxy logs as well. Put a body-size limit and request timeout at the ingress. Use deployment filesystem permissions to protect `.env` and the database directory.

## CPU embeddings (optional)

The T02 adapter is `app/services/embeddings.py`; its immutable manifest is `app/services/embedding_model.json`. It pins `intfloat/multilingual-e5-small` at revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, produces normalized 384-dimensional vectors, adds `query: ` / `passage: ` prefixes, rejects caller prefixes and inputs over 512 tokens after prefixing, and loads safe weights on CPU with `trust_remote_code=False`. It is not imported by an API route yet.

Loading is offline-only. The adapter resolves the cached snapshot with `local_files_only=True`, verifies the manifest SHA-256 values for `model.safetensors` and `tokenizer.json`, then loads from that verified path with `use_safetensors=True`. Serving and worker processes must use `HF_HUB_OFFLINE=1` so a request cannot trigger a model download; set it after the explicit setup step below.

The embedding stack is intentionally separate from `requirements.lock.txt` so the main CI lock does not install PyTorch. In a Python 3.11+ environment, install once:

```sh
python -m pip install -r requirements.embeddings.lock.txt
```

Then perform the explicit one-time download with network access:

```sh
env -u HF_HUB_OFFLINE python ../scripts/embeddings_smoke.py --download --repeats 3
```

For serving/worker processes and the offline smoke run:

```sh
export HF_HUB_OFFLINE=1
python ../scripts/embeddings_smoke.py --repeats 3
```

The setup downloads only the pinned safetensors weights and model/tokenizer support files, excluding alternate pickle/export weights. After setup, the smoke command is offline-only and fails with a clear setup message if the pinned snapshot is missing. The smoke command verifies both cached hashes and prints CPU dimensions, norms, timings and memory as JSON. Unit tests use fake encoders and do not download models. Input rejections use `UnsupportedInput`; model/cache/manifest faults use `EmbeddingError`. T13 maps unsupported input to archive `query_not_supported` while retaining live GitHub results; no API wiring is included here. Do not persist user ideas or embeddings. See [T02 evidence](../execution-plans/hybrid-search/T02_EVIDENCE.md).

## Configuration and storage

All backend settings live in `app/core/config.py`. `DATABASE_PATH` defaults to ignored `data/auth.sqlite3`. SQLite transactions make single-use handoffs and rate counts atomic across processes on one host. This is not a distributed rate limiter; migrate to shared PostgreSQL/Redis before multiple deployment hosts. Rate limits default to 20 auth requests per connection IP per 60 seconds, configurable through `RATE_LIMIT`/`RATE_WINDOW`. NAT users share this quota. Authentication and discovery request bodies, including chunked bodies, are capped at 4096 bytes (`MAX_AUTH_BODY`) by a small ASGI middleware that runs after throttling.

Authentication can run locally without credentials for health checks; login then returns 503. An invalid configured encryption key fails startup. No production credentials or fake provider are included. The GitHub simulator exists only under tests.

## LLM profiles (V0, merged)

Summaries are opt-in. `LLM_ACTIVE_PROFILE` selects one profile from the map in `app/core/config.py`; an empty value keeps summaries off. Each profile carries its provider, base URL, model, key reference, connect/first-token/total timeouts, max output tokens, temperature, context limit and streaming flag. The default `ollama` profile expects a local Ollama server; the `workers_ai` profile reads `WORKERS_AI_ACCOUNT_ID` and `WORKERS_AI_API_TOKEN` from the ignored `backend/.env`. No model name appears outside the central config.

`app/integrations/llm.py` is one OpenAI-compatible async client for both providers with streaming, deadlines and typed errors. At startup one tiny probe call runs as a background task; it never delays a request, a failure logs `llm_unavailable` with the profile, model and error type and sets `app.state.llm_available` to false (the initial value until the task finishes, or forever if the call hangs), and the task is cancelled at shutdown. Versioned prompts live in `app/prompts/`, and `summary_is_grounded` checks only that owner/repo names in a summary belong to the supplied list. Logs carry profile, model, counts and durations only, never idea text. `api_key_env` supports only the Workers AI token reference; an unsupported value fails configuration instead of reading the process environment.

Run the eval harness against a configured profile (the default set is an offline sample):

```sh
python scripts/llm_eval.py --profile ollama --limit 3
```

It prints one labelled tracker row with grounding, licence fidelity, first-word/total time and tidied-versus-raw quality. V0 adds no route or user-facing change; CI uses a fake transport and needs no key.

## Grounded result summary (V2a, merged #68)

`POST /v1/projects/search/summary` requires the normal session guard and shares the discovery rate limit and body limit. The body is only `{"full_names": [...]}` with at most ten `owner/name` identities; unknown or forged names are ignored. Name, description and licence come from the first page the server last served this account (bounded, account-scoped and kept for the same five-minute window as the cursor snapshot), so a client cannot inject repository text.

A request before any search, with no active profile, while the startup probe has not passed, or when the provider fails or exceeds `SUMMARY_DEADLINE` (default 15 seconds, up to 60) returns HTTP 200 with an SSE `done` event `{"grounded": false, "reason": ...}` and no summary events. At most `SUMMARY_MAX_CONCURRENT` summaries (default 1, cap 4) run per API process; a request over that bound gets reason `busy` without a provider call, and the slot is released on success, timeout, error or cancellation. It never changes `POST /v1/projects/search`. A finished reply is checked with `summary_is_grounded` before the first byte, so an ungrounded reply is also a no-summary result. The response is SSE (`event: summary` text chunks, then `event: done`), not a token stream: the provider stream is collected first so ungrounded text cannot reach the client. Logs carry profile, model, counts, reason and duration only.

## Spoken summaries (V3a, merged #74)

A grounded summary's SSE `done` event includes an opaque `summary_id` when the
validated text fits the speech limit. The authenticated
`GET /v1/voice/speech/{summary_id}` streams Deepgram MP3 as
`audio/mpeg`; it accepts no text. IDs are account-bound, expire after 300 seconds
and are kept only in a process-local LRU (existing cursor cache size/per-account
settings). Restart or eviction invalidates them; use one serving process or
sticky routing.

Configure `DEEPGRAM_API_KEY`, `DEEPGRAM_TTS_MODEL` (aura-2-thalia-en),
`SPEECH_DEADLINE` (30 seconds), `SPEECH_MAX_BYTES` (4 MiB),
`SPEECH_MAX_CHARS` (2000) and `SPEECH_MAX_CONCURRENT` (1). Deepgram Aura
accepts at most 2,000 characters per `/v1/speak` request, so an ID is issued
only when the validated text fits `SPEECH_MAX_CHARS`; a longer summary is still
returned and shown, just without an ID. Unknown/expired/other-account IDs return
typed `speech_not_found` (404); missing provider configuration or a pre-audio
failure returns retryable `speech_unavailable` (503); capacity returns retryable
`speech_busy` (503). Voice throttling returns the existing 429. After audio
headers, a deadline/provider/byte-limit failure closes partial audio; it cannot
become a JSON error. `SPEECH_DEADLINE` covers the whole stream, so a very slow
client can see audio cut off.

No audio is saved. Application logs contain only byte counts and server-side
latency, never IDs, text or audio. Retain `--no-access-log` and disable/redact
proxy access logs for this route so opaque URL IDs are not recorded. The
optional real-provider check is owner-run; automated tests use fake providers.

## Archive catalogue (T03, merged)

`app/core/archive_store.py` provides an opt-in catalogue, independent of auth. It is not constructed by the app factory and creates no database during ordinary API startup. It uses only standard-library `sqlite3`; no ORM or new dependency is installed. `ARCHIVE_DATABASE_PATH` and `ARCHIVE_CONTENT_PATH` must be separate from auth, including auth/archive journal sidecars and hardlink aliases. `ARCHIVE_BUSY_TIMEOUT_MS` defaults to 5000 (1-30000 allowed).

Run with a WAL-patched interpreter on a Linux-native WSL filesystem, never `/mnt/c`, `/mnt/e`, a network share or simultaneous Windows/Linux access. The verified local worker is `/home/sumukha/reporadar-worker-venv/bin/python` (Python 3.11.17, SQLite 3.53.1). Native Windows archive opening is refused; auth remains supported as before. The shared `app/core/sqlite_runtime.py::wal_is_fixed` checks the linked SQLite on every catalogue connection before opening/creating a file. It accepts 3.51.3+ and the documented 3.50.7/3.44.6 backport families; 3.46.1 is refused. Do not override the gate or replace system libraries.

The `.env.example` archive paths are relative to the working directory. If the checkout is under `/mnt/c` or `/mnt/e`, set absolute Linux-native archive paths as below before initializing it. Backend CI downloads the pinned CPython 3.11.17 standalone build from release `20261021`, verifies its SHA-256, and fails before testing unless its linked SQLite passes the same gate. The existing pip cache remains enabled. Archive tests skip only non-POSIX platforms; an unpatched SQLite on Linux fails rather than skipping tests.

From the checkout's `backend/` directory in WSL, an operator can initialize an empty catalogue explicitly:

```sh
export ARCHIVE_DATABASE_PATH="$HOME/.local/share/reporadar/archive/catalogue.sqlite3"
export ARCHIVE_CONTENT_PATH="$HOME/.local/share/reporadar/archive/content"
/home/sumukha/reporadar-worker-venv/bin/python -c 'from app.core.config import Settings; from app.core.archive_store import ArchiveStore; ArchiveStore(Settings()); print("Archive catalogue v1 ready")'
```

New catalogue directories are 0700; database/WAL/SHM files are 0600. Shared existing directories/files are refused without changing their permissions. Choose a new private directory instead of changing a shared parent. The content path is reserved configuration only: T03 creates no raw-content directory/files.

`ArchiveStore(Settings()).connect(write=True)` yields a short `BEGIN IMMEDIATE` write transaction; `connect()` yields a deferred transaction with a stable reader snapshot. Both commit on success, roll back on error and close the connection. Keep network calls, parsing, embedding and user work outside these contexts. Readers must also use the patched runtime. The lock wait is bounded by the configured timeout; a lock error must not trigger a reset.

Schema v1 has only `archive_repositories`, `archive_documents` and `archive_chunks`, with numeric repository IDs, unique revisions/chunk ordinals, foreign keys and pending/published/superseded document states. Repository metadata is an object-shaped JSON column; document provenance/hash/version fields remain nullable until acquisition supplies them. Renames update `full_name` for the same ID; names are deliberately not unique because an old name may be reused by a different repository. Active revision references are constrained to the same repository. T08 must enforce publication readiness before switching that pointer; T03 does not claim SQL/Milvus atomic publication.

Migrations are ordered in `MIGRATIONS`, use transactional individual statements (not implicitly committing `executescript`) and advance `PRAGMA user_version` only atomically. `PRAGMA application_id` identifies this catalogue. Repeated initialization preserves records; unknown databases and future schema versions are refused without migration. A failed first migration rolls back every table and version marker and can be retried. There is no destructive reset or downgrade command.

Future schema changes must append migration 2 or later; never edit migration 1 after delivery. Existing catalogues must upgrade through the same versioned path as new installations.

Migration 6 adds a positive `generation` to `archive_documents` and `archive_tasks`, defaulting existing rows to 1. Generation 1 keeps the original unsalted chunk IDs, so existing catalogues and pending replays stay valid. Later generations salt the chunk identity hash, which lets retired content be published again without reusing IDs a late Milvus delete may still target. Previous code refuses schema 6 exactly as it refuses any newer version.

Rollback: stop catalogue consumers and revert the T03 code; the existing API continues using its unchanged auth DB. Preserve the catalogue and any WAL/SHM together. Before a future upgrade, take a consistent snapshot using SQLite's backup API rather than copying a live main DB file alone. T21 owns encrypted backup/restore tooling. Never point the catalogue at auth, delete the database to bypass a migration error, or move a live WAL database between filesystems.

Evidence and reproducible tests: [T03 evidence](../execution-plans/hybrid-search/T03_EVIDENCE.md). Ingestion, raw-file writes, vector publication, queues, APIs and scheduling are later tasks.

## Archive GitHub reads (T04, merged)

`app/integrations/archive_github.py` is a worker-only reader. It is not imported by the API app and does not change the OAuth provider in `app/integrations/github.py`. It requires a dedicated `ARCHIVE_GITHUB_TOKEN` with public-read access; never configure an end-user OAuth token or reuse `GITHUB_CLIENT_SECRET`. The reader refuses to start without its own token and never logs it or forwards it to another origin.

`ARCHIVE_GITHUB_API_URL` must be an HTTPS origin (default `https://api.github.com`). Redirects are followed only within that origin, with `ARCHIVE_GITHUB_MAX_REDIRECTS` (default 3, 0-5). `ARCHIVE_GITHUB_TIMEOUT` defaults to 10 seconds (greater than 0, up to 30), `ARCHIVE_GITHUB_ATTEMPTS` to 3 (1-5), `ARCHIVE_GITHUB_METADATA_BYTES` to 512 KiB (1 KiB-2 MiB), `ARCHIVE_GITHUB_README_BYTES` to 256 KiB (1 KiB-1 MiB) and `ARCHIVE_GITHUB_RETRY_MAX_WAIT` to 5 seconds (greater than 0, up to 60).

The reader fetches repository metadata, verifies the returned numeric ID against the expected ID (including redirects), rejects non-public metadata and then fetches `/readme`. A metadata 404 is ambiguous (private, transferred, inaccessible or deleted) and raises `RepositoryNotFound`; it is not proof of deletion. After verified metadata, a README 404 means `readme_missing=True`. README JSON/base64 is decoded with strict size, padding and UTF-8 checks, and the decoded bytes must match the Git blob SHA retained as provenance. `fetch_blob` accepts only a 40-character file blob SHA and uses `/git/blobs/{sha}`, never a branch or commit ref, and verifies the decoded bytes against that SHA. If the README has no inline content, the caller can fetch that immutable blob separately.

Responses are typed with status, URL, headers, body, request ID, ETag, Last-Modified, retry-at and encoded/decoded byte counts. Bodies are streamed with encoded/decoded limits checked per decoded chunk before accumulation; a single compressed network chunk can transiently inflate before the cap is checked. Conditional `304` responses return the supplied cached metadata/README/blob only when it matches the expected repository ID/blob SHA; otherwise `CacheMiss` or a request error is raised. Long rate-limit waits (429, or 403 with exhausted quota or a rate-limit message) and long 5xx `Retry-After` values become `retry_at` values instead of sleeps. A headerless rate-limit `403` defaults to a 60-second retry time; plain or malformed `403` bodies remain `ArchiveForbidden`. Short 5xx waits honor the larger of provider delay and exponential backoff, capped by the configured wait limit. `401` stops the run; bounded 5xx and network failures are retried.

The reader does not crawl links, clone repositories, download arbitrary URLs or fetch submodules. It is not wired into an API route or worker yet; persistence, scheduling and ingestion are later tasks. Evidence: [T04 evidence](../execution-plans/hybrid-search/T04_EVIDENCE.md).

## Content preparation (T05, merged)

`app/services/archive_index.py::prepare_repository` prepares already-fetched metadata and decoded README bytes in memory. Reuse a loaded T02 `EmbeddingAdapter`; preparation only calls its real tokenizer counter, never vector inference. No model download, repository request, file write or database operation occurs here.

```python
from app.services.archive_index import prepare_repository

prepared = prepare_repository(
    {
        "id": 42,
        "full_name": "example/compass",
        "description": "Offline maps",
        "topics": ["maps"],
        "language": "Python",
    },
    b"# Features\nShared route planning.",
    adapter=adapter,  # the existing, loaded T02 adapter
    source_truncated=False,
)
# A later ingestion task embeds [chunk.text for chunk in prepared.chunks]
# with kind="passage"; text does not already contain the E5 prefix.
```

Metadata gets a strict 16 KiB budget. README input is capped at 256 KiB; at most 65,536 decoded characters are parsed with the already-locked `markdown-it-py==4.2.0`. HTML-bearing prose, images and navigation are discarded; ordinary Markdown/code becomes inert text. Output starts with an overview and continues through README sections in source order, at most eight chunks with zero overlap. Actual content counts are at most 400 tokens and final prefixed/titled counts at most 512. If a body chunk would end mid-word, it retreats to the nearest whitespace within the final 20% of the fitted piece, then rechecks both token budgets. Without a nearby boundary, it keeps the hard cut for CJK and long URLs/tokens. The next piece starts after whitespace; words remain in source order. `CHUNKER_VERSION` remains `sections-v1` because no content has been ingested. Bounds live in `core/config.py` and are part of the versioned format, not environment switches.

Inspect `readme_status` and `omissions`; metadata-only, parser-clipped and chunk-capped output must not be represented as a complete README. `semantic_hash` includes normalized semantic metadata/content, model identity and preparation versions, but not stars. Chunk keys also bind numeric repository ID and ordinal. `text_hash` is the UTF-8 SHA-256 of unprefixed chunk text; embedding reuse additionally requires the same model/preparation contract. Future rule changes need a new normalizer/chunker version and regenerated content. T08 owns obsolete-vector cleanup/publication; this function does not perform either.

Rollback is a code revert with no schema/data migration. Render output as plain text, never as trusted HTML. See [T05 evidence](../execution-plans/hybrid-search/T05_EVIDENCE.md) for tests, real-tokenizer verification, explicit clipping tradeoffs and remaining integration limits.

## Raw content and provenance (T06, merged)

`app/services/archive_content.py::persist_revision` writes bounded raw/normalized files and one `pending` catalogue revision in the same caller-owned write transaction. It requires `ArchiveStore.connect(write=True)` and schema v2. It does not call GitHub, embed text, write `archive_chunks`, publish a revision or use Milvus; T08/T09 own those steps.

```python
from app.core.archive_store import ArchiveStore
from app.services.archive_content import ArchiveContentStore, persist_revision

content = ArchiveContentStore(settings)
with ArchiveStore(settings).connect(write=True) as db:
    stored = persist_revision(
        db,
        content,
        metadata=repository_metadata,  # T04 RepositoryMetadata
        prepared=prepared,  # T05 PreparedRepository
        readme=readme_document,  # T04 ReadmeDocument, or None when absent
        source_ref=resolved_commit_sha,  # optional 40-hex commit SHA
        source_truncated=False,
    )
# stored.revision == prepared.semantic_hash; state is "pending"
```

Files live under `ARCHIVE_CONTENT_PATH` as `<kind>/<sha256[:2]>/<sha256>` for `raw` and `normalized`. Raw is the exact decoded README UTF-8 bytes. Normalized is canonical JSON (`prepared-v1`) with repository ID, semantic hash, normalizer/chunker/model versions, README status, omission flags and chunk text/hashes. `ARCHIVE_CONTENT_MAX_BYTES` is a defensive 1 MiB per-file bound; acquisition and preparation keep their smaller limits. No user query, idea, transcript, embedding or token is stored.

Schema v2 appends `normalized_path`, `source_endpoint`, `source_ref`, `blob_sha`, `etag`, `last_modified`, `raw_bytes` and `truncated` to `archive_documents`. Existing v1 rows keep NULL provenance and `truncated = 0`. `blob_sha` is the Git file blob SHA; `source_ref` is a separate optional resolved commit SHA. Do not use a branch name in either field.

The store rejects traversal, absolute paths, symlinked components/targets and non-regular targets. On POSIX, new roots/shards are 0700 and files 0600; shared existing permissions are refused without repair. Writes use an exclusive temporary file in the target shard, flush/fsync and atomic replace. Files are written before the document insert; if the insert fails, newly created files are removed. An identical replay is idempotent, creates no duplicate row/file and repairs a missing file; differing content or provenance raises `RevisionConflict` and is not overwritten. Reads verify the expected SHA-256.

Rollback: migration 2 is forward-only. Reverting only the T06 code after upgrade makes the T03 version check refuse the newer schema, so stop consumers and restore a pre-upgrade consistent snapshot, or keep the T06 code. Do not edit migration 1 or delete the catalogue to bypass a migration error. Content files are immutable; remove only unreferenced files after confirming no document points at them. See [T06 evidence](../execution-plans/hybrid-search/T06_EVIDENCE.md) for tests, the local Windows limitation and Linux-CI coverage of POSIX permission/symlink and upgrade cases.

## Local vector collection adapter (T07, merged)

`app/integrations/milvus.py` provides synchronous `MilvusAdapter`, `VectorChunk` and `ScalarFilters`. Nothing imports it from API startup. Create it explicitly with `MilvusAdapter.connect(Settings(), ModelManifest.load())`, then call `verify_collection()` from the worker setup path; it checks and loads the collection but never creates it. Only the operator `init-collection` command calls `ensure_collection()`, which creates a missing collection and index (never dropping or replacing one) and reports what it created. Close the client in `finally`. Keep blocking SDK calls outside an async request loop. T13 implements request admission and the total hybrid deadline.

Use the already-pinned `pymilvus==2.6.17` and Milvus 2.6.26 from [the local runbook](../infra/milvus/README.md). Settings are `MILVUS_URI` (explicit HTTP 127.0.0.1 port), `MILVUS_TOKEN` (non-default `user:password`, at least 16 password characters), `MILVUS_PROFILE` (`gpu` default, or explicitly `cpu`), `MILVUS_COLLECTION` (`repo_chunks_e5small_v1`), `MILVUS_TIMEOUT` (10 seconds, >0 to 30), `MILVUS_BUILD_TIMEOUT` (120 seconds, >0 to 120), and `MILVUS_BATCH_SIZE` (64, 1-64). Secrets belong only in ignored environment files. Ordinary auth/search startup still needs no Milvus credentials/server.

The generation fingerprint covers the complete T02 manifest, query/passage prefixes, normalized IP, schema version and scalar bounds. Collection description and every row carry that identity. Setup checks exact fields, dimensions, primary key, Strong consistency and disabled dynamic fields before creating a missing vector index or loading. An existing mismatch is refused without repair/drop. GPU_CAGRA and HNSW use IP; only the selected collection is loaded. A configured alias is rejected by checking the canonical collection name, so an old alias cannot silently direct writes/search to another generation. Alias switching and a durable activation record belong to T08; T07 never changes an alias.

`upsert(chunks)` accepts a nonempty list/tuple of at most the configured batch size, rejects duplicate IDs within a batch, and checks the returned count and IDs. Repeating the same deterministic keys updates the same records. There is no automatic adapter replay after an uncertain or partial write: retry the complete stable-ID batch, then use `ready(chunks)` to compare all expected metadata and vectors under Strong consistency. A missing/old/mismatched row yields false; an unavailable/unloaded index raises an error. Readiness is not SQL activation or proof that growing rows have finished indexing. `delete(chunk_ids)` accepts bounded explicit SHA256 keys only; it cannot execute a caller-supplied delete expression.

Rows contain `chunk_id`, `repo_id`, SHA256 content `revision`, `model_revision`, derived `generation`, `language`, `license`, Unix-seconds `pushed_at`, ordinal 0-7, `section`, bounded `snippet` and `vector`. The caller supplies the snippet (max 2048 UTF-8 bytes); full chunk text stays in the catalogue. Section is at most 512 bytes and language/license at most 128 each. Oversized values are rejected, never silently clipped. Unit-normalized finite vectors must have exactly 384 components.

`search(vector, limit=200, filters=ScalarFilters(...))` accepts 1-1000 hits and only language/license strings, a nonnegative Unix-seconds `pushed_after`, and a positive numeric `repo_id`. Values go through Milvus filter parameters, never expression interpolation. It returns bounded chunk metadata and raw IP scores, without vectors. Scores are not probabilities. No implicit rolling cutoff, visibility/license policy, active-revision filtering or repository-level ranking is applied here; later services must enforce those before serving results. The query vector is transient and never written.

Each operation passes the remaining configured budget to SDK calls; the adapter adds no retry loop and rejects responses arriving after its deadline. The pinned synchronous SDK has its own finite retries and can overshoot an operation budget during an in-flight call/backoff. This is not a hard cancellation guarantee; a late write may have committed, so reconcile/retry the same IDs. Retryable transport/timeouts/rate limits become `MilvusUnavailable`; other SDK errors become sanitized `MilvusOperationError`; input/schema mismatches become `MilvusContractError`. SDK loggers used by this synchronous path suppress raw diagnostics process-wide once the adapter is initialized; preserve private server logs separately when diagnosing failures.

Real synthetic verification (after starting exactly one profile with private credentials):

```powershell
$env:PYTHONPATH = 'backend'
$env:RUN_MILVUS_INTEGRATION = '1'
$env:MILVUS_PROFILE = 'gpu'
# Set MILVUS_URI/MILVUS_TOKEN privately using infra/milvus/README.md.
python -m pytest backend/tests/test_milvus_integration.py -q -s
Remove-Item Env:MILVUS_TOKEN,Env:RUN_MILVUS_INTEGRATION
```

Run from the repo root; Linux uses the equivalent exports and the supported worker interpreter. This opt-in test creates a unique `reporadar_t07_*` collection and synthetic alias, drops only its own resources, and never resets a configured archive. It proves all 1000 rows indexed, Strong read-back, max top-K, parameter filters (including quote injection), repeat/update/delete and alias rejection. It does not ingest user ideas or GitHub content. See [T07 evidence](../execution-plans/hybrid-search/T07_EVIDENCE.md) for exact versions, resource samples and limits.

Rollback: stop consumers and revert T07; auth and existing keyword search are unaffected. No SQL migration or alias activation occurs. Preserve real collection data; never delete a collection to repair a generation mismatch. A future model/schema change requires a newly named collection and T08's validated activation, not modifying the existing collection in place.

## Worker credentials and real-run preflight

### One private worker-token location

Keep one authoritative copy of `ARCHIVE_GITHUB_TOKEN` in the **worker checkout's
ignored `backend/.env`**, on the Linux-native WSL filesystem:
`/home/sumukha/<worker-checkout>/backend/.env`. Run manual commands from that
`backend/` directory; configure the scheduler to use the same directory. This is
the one worker configuration location, not an extra file for each Git worktree.
Set its mode to **0600** (owner read/write only):

```sh
# From the designated Linux worker checkout's backend/ directory:
chmod 600 .env
```

Do not keep additional worker-token copies in the Windows main checkout or old
task worktrees. The operator should consolidate any existing copies privately,
verify the designated worker works, then remove obsolete copies without printing
their contents. This documentation does not claim that cleanup has been performed.
Never paste the value into commands, logs, evidence or Git; rotate it only in this
one file. See the [scheduler credential instructions](../infra/scheduler/README.md).

### Before a real run

- Save work, close unneeded heavy apps and check Windows host free RAM before
  starting WSL, the worker and Milvus. Leave headroom for all three; do not start
  another model or integration run on an already constrained laptop.
- If WSL fails with `ERROR_NO_SYSTEM_RESOURCES` (including the HCS-prefixed form),
  use **Windows Restart**, not Shut down. Fast Startup can preserve the stuck state;
  a full Restart cleared it in the [T18 run](../execution-plans/hybrid-search/T18_EVIDENCE.md).
- Start only the Milvus Compose profile the approved run needs, using the
  [Milvus runbook](../infra/milvus/README.md). Stop that profile afterwards with
  ordinary `down`, preserving volumes; never `down -v` or prune.
- Do not change `.wslconfig` without the owner's approval.

Lowering worker peak memory, for example through smaller embedding batches,
remains **open before the 10k pilot**. Measure it and obtain separate pilot
approval; this preflight neither implements that optimization nor authorizes a
larger run. The T18 VM stop's root cause was unconfirmed; these steps are operator
precautions, not a claim that memory tuning has been validated.

## Single-repository ingestion (T09, merged)

`app/workers/archive.py` is a local operator command, not an API route or scheduler. It resolves one repository by numeric GitHub ID, applies the archive policy, and either publishes a new revision or reports unchanged semantic content.

```sh
# Run from backend/ with the Linux/WSL worker interpreter and private env.
# Once per fresh Milvus or renamed MILVUS_COLLECTION (T30 U6); needs only
# Milvus and the pinned manifest. Existing collections need no action.
python -m app.workers.archive init-collection
python -m app.workers.archive ingest --repo-id 123456
```

Preflight fails closed with a sanitized JSON error and non-zero exit when settings are invalid, `ARCHIVE_GITHUB_TOKEN` is missing, the pinned E5 model is not cached offline, Milvus is unreachable/not 2.6/mismatched/unloaded, the configured collection or its index does not exist (run `init-collection`; the worker never creates one), the archive catalogue cannot open under the WAL gate, or free disk is below `ARCHIVE_MIN_FREE_BYTES` (default 2 GiB).

Eligibility refuses non-public, archived and fork repositories, `pushed_at` older than the rolling UTC 365-day cutoff (the exact boundary is eligible), missing SPDX licences and licences outside `ARCHIVE_LICENSE_ALLOWLIST`. There is no built-in allowlist because the licence policy is not approved yet; an empty list refuses everything. A missing README still publishes the T05 metadata-only overview.

The command resolves metadata by numeric ID (never owner/name identity), checks policy before downloading the README through T04, and rechecks the numeric identity and eligibility after content acquisition. It prepares passages and checks the complete active revision before persisting a new T06 pending revision. An identical semantic hash returns `{"result":"unchanged"}` with zero embedding calls and zero Milvus writes. For changed content, section titles obey both token and Milvus byte limits before preparation identities are calculated. It embeds each T05 passage with `passage:`, builds bounded T07 vectors, publishes through T08's staged/read-back/activation path and runs bounded reconciliation. Replays after a partial vector write reuse the same deterministic IDs.

Both content and catalogue disk locations are checked. The owner-approved fastapi/typer (229937405), MIT pilot published eight chunks, replayed with zero embedding calls/writes, and returned eight active search hits on the GPU profile. Its zero indexed rows do not establish CAGRA acceleration or capacity; broader ingestion policy remains unapproved. See the evidence below.

Output is one sanitized JSON line with `repo_id`, revision, chunk/embed/vector counts, timings and `result` (`published`, `unchanged`, `refused` or `failed`). It never prints the worker token, README text or user data. Exit code is 0 only for `published`/`unchanged`.

## Publication generations (T19a, merged)

A retired revision keeps a `cleanup` tombstone in `archive_tasks` because a timed-out Milvus delete may still apply on the server. Reusing the same chunk IDs would let that late delete remove the newly published vectors. `persist_revision` therefore allocates a per-repository publication generation and `archive_index.with_generation` salts the chunk identity hash for generations above 1. An unchanged active revision still returns `unchanged` with zero embedding calls; a revision that returns after retirement is persisted as a new generation and published with IDs disjoint from the retired set. Same-generation reuse after cleanup remains quarantined. This is the T17 follow-up A→B→A fix; it does not add a scheduler or a refresh command.

## Bounded archive backfill (T18, merged)

`python -m app.workers.archive backfill --cap 1000` is a manual, serial local-worker command. It persists T16 partition pages, T17 leases/checkpoints and numeric-ID outcomes so a stopped pilot resumes without duplicate repository ingestion. It uses the approved D2 SPDX list exactly, keeps REST and search request accounting separate, leaves long GitHub waits as a durable `retry_at`, and writes a sanitized JSON-lines partition log beside the private catalogue. It reports `curated` or `partial` coverage only; it never claims a complete year. No scheduler is installed. The owner-approved real 1k run (2026-11-10) stopped at `cap` with 206 published and 794 licence-skipped, and resumed without duplicates after a deliberate kill and an unplanned WSL stop ([Phase B evidence](../execution-plans/hybrid-search/T18_EVIDENCE.md#phase-b-real-1k-sample-2026-11-10)). `--cap` (1-1000) bounds kept repositories (published, unchanged or still pending); `--examine` (up to 5000, default `--cap`) bounds admitted candidates, so licence skips can be replaced until `--cap` are kept. The run stops with `cap` or `examine` respectively, and both exit 0. The owner-approved growth run is `backfill --cap 1000 --examine 5000` (2026-11-16). Any 10k pilot needs separate owner approval. Follow the [real-run preflight](#before-a-real-run) before starting services.

Operator limits: no bulk crawl, scheduler, public ingestion API or corpus acquisition before policy approval. Run it only against an explicitly approved public repository and licence, with `HF_HUB_OFFLINE=1` and private `ARCHIVE_GITHUB_TOKEN`/`MILVUS_TOKEN`. Before activation, stopping the command leaves the previous published revision serving; after activation, stopping it does not undo the new revision. Retry failures by the same numeric ID without deleting catalogue/content/vector data. Evidence: [T09 evidence](../execution-plans/hybrid-search/T09_EVIDENCE.md).

## Manual weekly refresh (T19b, merged)

`python -m app.workers.archive refresh [--sweep-buckets N] [--cap N]` is one manual, serial weekly refresh. It is not an API route or scheduler. The run identity is the most recent Saturday 22:00 UTC boundary, so re-running the same boundary resumes unfinished work and a completed boundary returns its stored summary without reprocessing. Every known numeric ID is reconciled; recent discovery covers the last completed boundary minus 48 hours (the first run uses the preceding week), and one 28-day bucket of the rolling 365-day window is swept per run by default. `--sweep-buckets` accepts 1-14; the bucket index advances only after a completed run, and the next run retries the bucket of a capped or partial run, so no coverage is skipped. Discovery uses the durable T16/T17 partition/page checkpoints and the partition limit, so a resume repeats no search. `--cap` (0-1000, default 0) bounds repositories not yet in the catalogue; the count is durable across resumes and known IDs always reconcile. `--cap 0` reconciles known IDs only and stops with `cap`. Any admission above 0 needs the owner's explicit approval (D1). Like `backfill`, `refresh` refuses to start unless `ARCHIVE_LICENSE_ALLOWLIST` is exactly the approved D2 list.

Metadata and README reads are conditional. The catalogue stores `payload_version: 2` with ETag/Last-Modified validators, description/topics/language, stars and the existing scalar fields. A `304` reuses the cached body, and a README `304` never fetches the blob. Legacy metadata rows fall back to one full read and are upgraded. Unchanged semantic content makes zero embedding calls; a star-only or other scalar change updates metadata in place without embedding. A changed description/topics, model revision or chunker version re-embeds; a removed README publishes the metadata-only overview and retires the old chunks through the existing safe publication path.

Output is one sanitized JSON summary: `coverage` (`complete`/`partial`), `stop_reason`, `last_attempt_at`, `last_complete_at`, `last_completed_boundary`, known/discovered/repository counts, published/unchanged/failed/pending counts, skipped reasons, bytes and separate search/REST request counts. `last_completed_boundary` and the sweep index advance only on `finished`; quota/rate-limit pauses store a server-derived `retry_at`. A revision superseded during publication triggers one bounded reconcile and retry; if it still cannot publish, the repository stays `pending` with reason `superseded` and the run is partial, never a `dependency` failure. A `dependency` stop (model, Milvus, disk or another infrastructure error) leaves the repository `pending` and reports only the exception class as `dependency_error` (for example `OSError`), never its message (T30 U26).

Run it from `backend/` with the WSL worker interpreter, private `ARCHIVE_GITHUB_TOKEN`/`MILVUS_TOKEN` and `HF_HUB_OFFLINE=1`. Rollback is a code revert: there is no migration, refresh rows use the existing additive run/state tables, and older code ignores the extra metadata keys. No real refresh was run in T19b; T20 owns retention/removal and T23 owns host scheduling. See [T19 evidence](../execution-plans/hybrid-search/T19_EVIDENCE.md).

## Suppression and retirement sweep (T20)

`python -m app.workers.archive retire [--limit N] [--remove-repo-id ID ...]` is the manual daily privacy/removal sweep (D4). It is not an API route or scheduler; T23 owns scheduling. Like `backfill` and `refresh`, it refuses to start unless `ARCHIVE_LICENSE_ALLOWLIST` is exactly the approved D2 list, because a wrong allowlist would otherwise suppress every repository as `licence`.

- Suppression is logical first. A row in `archive_suppressions` stops serving immediately (T10 already filters on it). Reasons are `not_public`, `archived`, `not_found` (ambiguous 404: private, transferred or deleted, never recorded as "deleted"), `identity_mismatch`, `licence`, `blocked` (451) and `operator` (owner removal). Ingest refuses a suppressed repository.
- Every decision is also appended to `suppression-ledger.jsonl`, an fsynced, private (0600), content-free file beside the catalogue: ID, action, reason, time and format version only. It is not part of the SQLite file, so a historical backup never carries or rolls it back. Each sweep starts by reapplying it to the catalogue; a T22 restore does the same in quarantine.
- Purge is bounded and idempotent. It clears the active revision and records cleanup tombstones (keeping the T19a generation high-water mark), then deletes vectors, then the content files no other repository references, then the catalogue rows. Any step can fail and be retried. A purge re-checks its decision inside the write transaction, so a stale decision cannot remove a newer safe revision.
- The sweep finishes purging already-suppressed repositories. It then re-checks each known repository by numeric ID: private/not-found/identity/archived/451 and licence changes are suppressed and purged; past the 365-day window, or a fork, is purged without suppression. Finally it re-checks suppressed IDs and lifts any that are public and eligible again, except `operator`.
- Credential failures, quota/5xx and a broad 403 stop the sweep with nothing removed.
- Orphan vectors (T30 U24): under the writer lock, the sweep lists up to `--limit` Milvus vectors whose repository has no `archive_repositories` row and deletes them in `MILVUS_BATCH_SIZE` batches; any rest go in the next run. A repository row is always written before its vectors and removed only after them, both under the writer, so such a vector can never be published or served again. An empty catalogue skips this step, and a Milvus failure counts as one `issues` instead of failing the run. The summary reports `orphans`.
- Retention (D3): content files no document references are deleted after 30 days. Content-free run history older than 90 days is compacted, keeping the run that holds `MAX(fence)` and backfill runs (their cap lives in the run) and re-pointing repository tombstones to the kept run.

Run it from `backend/` with the WSL worker interpreter, private `ARCHIVE_GITHUB_TOKEN`/`MILVUS_TOKEN` and `HF_HUB_OFFLINE=1`. Migration 7 rebuilds `archive_suppressions` with the wider reason set and keeps its rows; previous code refuses schema 7. Rollback after migration means restoring the pre-upgrade snapshot. Purges are not reversible: a purged repository returns only through a new ingest after its suppression is lifted. Offline backups are not erased by a purge; T21/T22 reapply the ledger on restore.

## Encrypted backups (T21)

`python -m app.workers.archive backup` exports one encrypted restic snapshot of the archive. `backup --verify` restores the latest snapshot into a private temporary folder, checks every manifest hash plus `restic check`, and deletes the restore. Neither command runs on a schedule; T23 owns scheduling.

- **What is backed up.** The catalogue is copied with SQLite's backup API, so committed WAL state is included and the live file is never copied raw. Only the content files that copy references are included, each hash-verified. A `manifest.json` records the catalogue and file hashes, the model manifest and the policy. The current suppression ledger is **never** included: a restore (T22) must reapply the current ledger instead. Milvus vectors are rebuildable and are not backed up.
- **Consistency.** The copy runs under the writer lock, so no publication, purge, refresh or retention runs meanwhile. A live lease makes the export stop with `WriterBusy`.
- **Plaintext handling.** The private plaintext staging folder is always deleted, on success, failure or interruption. Only a successful restic snapshot counts as a backup. A failed export leaves no snapshot and no manifest.
- **Expiry and disk.** Each run then calls `restic forget --keep-within 7d --prune` (D5). The export refuses to start without enough free disk for the staging copy plus `ARCHIVE_MIN_FREE_BYTES`.
- **Destination.** `ARCHIVE_BACKUP_REPOSITORY` must be an existing, already-initialised restic repository on a different volume from the catalogue and outside the catalogue/content tree. The export never creates it.
- **Password.** `ARCHIVE_BACKUP_PASSWORD_FILE` is a private (0600) file that only restic reads. The application never opens, logs or prints it. `ARCHIVE_BACKUP_RESTIC` names the restic binary (default `restic`).
- **Errors.** restic errors are reported as `restic <command> failed (exit N)`, without restic's own output.

Owner-approved destination (2026-11-11, a change to D6): a subfolder of the owner's Google Drive for desktop sync folder on `D:`, encrypted by restic before it syncs. Caveats:
- Drive Trash keeps deleted pack files for 30 days, so the 7-day expiry is fully effective only once the Trash empties.
- A synced folder can propagate ransomware; Drive version history mitigates this.

The real repository and password file are created by the owner, never by this code. See [T21 evidence](../execution-plans/hybrid-search/T21_EVIDENCE.md).

## Restore into quarantine (T22)

`python -m app.workers.archive restore [--snapshot ID]` restores one T21 snapshot (default `latest`) into a private `restore-quarantine/` folder beside the catalogue. It never touches the live archive. `restore --activate` is a separate, explicit step that swaps a ready quarantine in. Both refuse to start unless `ARCHIVE_LICENSE_ALLOWLIST` is exactly the approved D2 list.

- **Checks before anything is trusted.** Exactly one manifest; manifest version; the catalogue and every content file match their SHA-256 and size; the restored tree holds exactly the catalogue, the manifest and the listed files (no extras, links or ledger); every file the catalogue references is listed; the manifest model and every document's model revision equal the pinned model; schema no newer than this code (an older one is migrated inside the quarantine); SQLite integrity and foreign keys; stored repository IDs match their rows. Any failure deletes the restored plaintext and reports a sanitized reason.
- **Current suppression wins.** The ledger beside the live catalogue is *trusted* only if it is a private, parseable file that holds every suppression the live catalogue enforces. A trusted ledger is reapplied exactly (T20 `reapply`). A **missing** or **stale** ledger adds every known decision (ledger plus live suppressions) without lifting any, and then every remaining repository is re-checked by numeric ID on GitHub with the T20 sweep rules; new suppressions go to the ledger. If GitHub stops (credential, quota, 5xx, 403) or any answer is inconclusive, nothing is kept. Like `retire`, the re-check appends its new suppressions (content-free) to the **live** ledger, because they are current GitHub facts; the next `retire` applies them to the live catalogue. An unsafe or unreadable ledger is refused: repair it first.
- **Purge in quarantine.** Suppressed repositories are purged, then any repository whose stored facts fail the archive policy (365-day window, licence, fork, archived, visibility) is purged without a ledger entry. A row whose facts are unusable, or an older (pre-T19b) row without language, is kept and forces the GitHub re-check even under a trusted ledger. The re-check stores fresh metadata, so rebuilt vectors carry the right language. Quarantine purges never touch Milvus. A verdict where the offline step alone removed every repository carries a `warning`.
- **Verdict.** Only a run that passes everything writes `verdict.json` (`ready: true`, snapshot, ledger state, counts, catalogue hash) and prints `result: "quarantined"`.
- **Activation.** Stop the API first. Under the writer lock it refuses a quarantine without a ready verdict or whose catalogue changed since, reapplies ledger decisions made since the restore and purges again, then embeds every active chunk, upserts it and reads it back strongly. Only then does it move the live catalogue and content to `restore-previous-<UTC time>/` and rename the quarantine in. A failed rename is rolled back. Afterwards it deletes the vectors of chunks the replaced archive had and the restored one does not (`orphan_vectors`; a failure exits 1 but is harmless because serving ignores chunks outside the active set). Activation also carries the live fence and per-repository generation high-water marks into content-free rows before the swap; unavailable live counters refuse activation with a sanitized failure summary rather than resetting them.
- **After activation.** Restart the API: its visibility cache (at most 15 minutes, fresh GitHub reads only) and pagination snapshots (5 minutes) are process-local, so a restart clears them. Then run `retire`. Keep `restore-previous-*` until you are satisfied; rolling back is renaming it back (API stopped). Delete it afterwards, because the T20 sweep does not look inside it.

Run it from `backend/` with the WSL worker interpreter and the same private settings as `backup`; `--activate` also needs Milvus, the offline model (`HF_HUB_OFFLINE=1`) and `MILVUS_TOKEN`. There is no migration. See [T22 evidence](../execution-plans/hybrid-search/T22_EVIDENCE.md).

## Scheduled weekly and daily jobs (T23)

`python -m app.workers.schedule run weekly` runs `refresh` then `backup`; `run daily` runs `retire`. Each step is the normal `python -m app.workers.archive` command with its defaults, so `refresh` keeps `--cap 0` until the owner approves admissions (D1). The weekly period is the same Saturday 22:00 UTC (Sunday 03:30 Asia/Kolkata) boundary `refresh` uses, so scheduled, catch-up and manual launches in one week resume one run. A private `schedule.lock` beside the catalogue lets only one job run at a time; an overlapping launch runs nothing and exits 1. Each step's summary is reduced to allowlisted counts, timings, stop reasons and IDs and appended to the private `schedule-log.jsonl` (0600, last 400 lines). `python -m app.workers.schedule status` prints, per job, the current due period, whether it was missed, the next due time and each step's last attempt, state (`complete`/`partial`/`failed`) and last success.

Windows Task Scheduler is the only scheduler. Its templates and the import, dry-run, enable/disable, status, retry and credential steps are in [infra/scheduler](../infra/scheduler/README.md). The templates import **disabled**; enabling them needs the owner's approval. A sleeping or switched-off laptop does not run them; they catch up when Windows is next up and the owner is signed in. When the optional `ARCHIVE_SCHEDULE_*` commands are set, a job that needs Milvus starts Docker Desktop and the GPU Milvus stack if they are down, waits (bounded) for the collection to load, and stops only what it started; if Milvus never becomes ready, `refresh`/`retire` are skipped and `backup` still runs. There is no migration; rollback is unregistering the tasks and reverting the code.

## API

- `POST /auth/github/start`: app PKCE challenge and exact allowlisted return URI; returns GitHub authorization URL and state.
- `GET /auth/github/callback`: consumes state, exchanges GitHub code and verifies identity; redirects with a 60-second, single-use handoff bound to the app's PKCE proof.
- `POST /auth/session`: exchanges handoff/proof for a separate RepoRadar session and account.
- `GET /auth/me`: account for a valid Bearer RepoRadar session.
- `POST /auth/logout`: revokes the current session.

See [authentication design](../docs/AUTHENTICATION.md). Do not use GitHub access tokens as app Bearer tokens.

## Quality pipeline

The lock includes patched cryptography and pinned free test/security tools. pytest-cov enforces the application coverage policy through scripts/quality.py; Ruff and Bandit check code. pip-audit scans the pinned dependency graph. Unhandled request crashes emit only a sanitized event, declared route template and exception class, without private error/request data. See [quality pipeline](../docs/QUALITY_PIPELINE.md) for local commands, coverage gates and limits of local crash capture.

## Discovery integration
Authenticated endpoints: `POST /projects/search` accepts `{idea, page}` and optional `per_page`, `sort` and `order`; `GET /projects/{owner}/{name}` assembles public repository metadata, up to three releases, languages, README and twelve contributors. `GET /favourites`, `PUT /favourites/{owner}/{name}` and `DELETE /favourites/{owner}/{name}` persist app-local favourites per GitHub identity. Saving a favourite does not star it on GitHub.

The standalone keyword search controls are implemented and verified by contract tests. Ordinary ideas retain the existing six-keyword normalization and public-only/unarchived repository scope. Missing GitHub sections return empty collections so the UI can omit them. Provider errors remain explicit errors rather than zero results. Favourite cards are saved snapshots; details fetch current public data. Milvus semantic matching, advanced query syntax and relevance evaluation remain planned.

| Search field | Accepted values and default |
| --- | --- |
| `idea` | 2-1,000 characters; letters, digits and combining marks of any script form keywords (underscores and hyphens kept, other characters separate words); retained keywords must fit 256 characters, excluding the fixed qualifiers |
| `page` | 1-50, default 1; starting offset must be below 1,000 using the effective page size |
| `per_page` | 1-100; omission or null uses `Settings.search_page_size`, default 20 |
| `sort` | `stars`, `forks`, `updated`; omission or null uses best match and omits upstream sorting parameters |
| `order` | `desc` or `asc`, default `desc`; ignored without an explicit sort |

Existing response fields are preserved; `per_page`, `sort` and `order` report effective values. Best match is represented as `sort: "relevance", order: "desc"`. Invalid input and pages return 422 before calling GitHub; an overlong keyword query is rejected without truncation. Search responses have a separate configurable `MAX_GITHUB_SEARCH_RESPONSE` budget of 1 MiB (1 KiB-2 MiB allowed); other GitHub reads retain the general 512 KiB default. Oversized provider responses remain explicit errors. When GitHub rate-limits a discovery read beyond the bounded retry budget, the 503 response carries `Retry-After` with GitHub's requested wait (60 seconds when GitHub gives no timing headers); other provider failures carry none. Searches use the signed-in user's own GitHub token, so GitHub's per-user search quota applies. Limits, timeouts and retries are centralized in Settings.

Contract tests use real API/session/storage/provider code with a mocked HTTP transport. A single direct public GitHub search verified that an ordinary 100-item payload exceeded the old general budget; this does not validate the application's live OAuth search flow or semantic relevance. Source: [GitHub Search API](https://docs.github.com/en/rest/search/search).
# Source eligibility helpers (T10, merged)

`app.services.eligibility.EligibilityService` accepts `ArchiveStore.connect`, a
dedicated T04 `ArchiveGitHubReader`, and central `Settings`. Call `check` with
bounded T07 archive hits and same-request raw live metadata keyed by expected
numeric repository ID. The result keeps live and archive evidence separate and
reports sanitized incomplete reasons. The legacy API is unchanged.

Archive evidence requires T08's active published complete revision, no persistent
suppression, and both catalogue/current push times inside the fixed request's UTC
365-day window. Live hits require public/unarchived matching numeric identity;
they do not require archive membership, age or licence eligibility. Matching live
metadata avoids another HTTP request. Archive-only validation uses the dedicated
public-read credential, never an end-user token.

`ARCHIVE_VISIBILITY_TTL_SECONDS` defaults to 900, bounded 1–900; cached checks are
ID-bound and capped at 1,000 entries. Migration 3 adds sticky content-free
suppression independent of content rows. A 404 is ambiguous and never proves
deletion; outages/401 do not purge data. No automatic unsuppression is provided.
Production serving stays gated by **D4** and the T15 route; T13 consumes this
service internally. See
[T10 evidence](../execution-plans/hybrid-search/T10_EVIDENCE.md) for tests and rollback.

## Keyword candidate source (T11, merged)

`app.services.keyword_query` now holds the one bounded GitHub keyword compiler
used by both the compatibility route and the internal candidate source. It keeps
the merged stop words, Unicode handling, six-keyword limit and 256-character
bound. `POST /projects/search` still returns its existing response fields,
default page size, sort/order defaults and 422 messages.

`app.services.keyword_candidates.GitHubKeywordCandidates.search(token, idea,
filters=None)` requests one 100-item live page with the fixed public/unarchived
scope. It returns ranked candidates plus a per-source status: `ok` (including a
completed empty result), `incomplete` (partial hits retained when GitHub reports
`incomplete_results`), `query_not_supported` (no safe keyword query; no provider
call) or `failed` (sanitized rate-limit, availability or invalid-response
status). Live candidates keep their public/unarchived scope and do not inherit
the archive 365-day or licence-content gates.

Only typed `language` and `license` filters are translated; values are bounded,
multi-word values are quoted, and unsafe characters are rejected before the
provider call. The source stores no idea, transcript or embedding and is not yet
wired into an API route. T13 orchestration and T14 cursors are implemented;
the versioned endpoint remains T15 work. See
[T11 evidence](../execution-plans/hybrid-search/T11_EVIDENCE.md) for the
tests-first record and limits.

## Rank fusion (T12, merged)

`app.services.rank_fusion.fuse_candidates(github, archive=(), *,
archive_status="ok")` is one pure helper over the real T11 `KeywordCandidates`
and T10 `ArchiveEvidence` values; it performs no HTTP, Milvus, SQLite or file
access. It collapses archive chunks to the best chunk per numeric repository ID
(highest score, then lowest ordinal, then chunk ID), deduplicates and orders each
source, and caps each source at 100 repositories. The union never requires a
repository to appear in both sources, so older or live-only results survive.

Order is keyword-first (D8 option A, ranking version `keyword-first-v1`): every
repository the GitHub keyword source returned keeps its keyword order, then
archive-only repositories follow in archive rank order, with numeric repository
ID as the deterministic tie-break. The archive therefore
cannot displace a keyword result; archive-only results may rank above keyword
results again only through a new ranking version that passes the D8 B gate.
`rrf_score` is still reported for the
mobile contract and keeps its previous definition (equal source weights and
`k=60`: the sum of `1 / (60 + source_rank)` over the sources containing the
repository), but it no longer decides the order. The score is a ranking value
only, not a match probability or percentage.

Snippets the worker cut at the 2,048-byte limit (within 3 bytes of it) are
served as excerpts ending on a whole word with `…`; shorter snippets are whole
chunks and pass unchanged (T30 U5).

Current live metadata wins a card conflict; archive snippet/section/revision/
chunk provenance is attached only for eligible, current `ArchiveEvidence`, and
malformed or mismatched evidence is dropped. Licences are reported as SPDX IDs
from `license.spdx_id` (never a GitHub filter keyword); a case-only difference
such as `mit` versus `MIT` is not a conflict. `FusedResults.total` is always
`None` because source totals are never added, and both sources' health status is
preserved. The legacy `POST /projects/search` contract is unchanged and no route
uses this helper yet; T13 orchestration and T14 cursors are implemented, and
T15 owns the versioned endpoint. See
[T12 evidence](../execution-plans/hybrid-search/T12_EVIDENCE.md) for the
tests-first record and limits.

## Hybrid orchestration (T13, merged)

`app.services.hybrid_search.HybridSearchService(settings, github, embeddings,
vectors, eligibility, *, executor=None)` is the one internal orchestration
service. `async search(token, idea, *, language=None, license=None)` returns a
`HybridSearchResult` with the T12 `FusedResults`, an overall status (`ok`,
`empty`, `degraded`, `incomplete`, `busy`) and a sanitized archive reason. It
owns no route, cursor or persistence; T15 exposes it and T14 adds pagination.

Both sources start as concurrent asyncio tasks. The live task calls
`GitHubKeywordCandidates.search`. The archive task embeds the full idea once with
T02 (`kind="query"`, so the adapter applies the `query: ` prefix), searches T07
`MilvusAdapter.search` starting at 200 chunks, doubles the limit while fewer
than 100 distinct repositories are found, and stops at 1,000 or on a short page.
T08 `filter_active_hits` runs inside T10 `EligibilityService.check` together with
the ID-bound public check; T13 never re-implements it.

One overall budget (`HYBRID_SEARCH_BUDGET`, default 8 seconds) becomes a
monotonic deadline. Admission, embedding, GitHub, Milvus and T10 validation each
receive `min(remaining, setting)`. T07 has no deadline parameter, so T13 bounds
the synchronous call externally with `asyncio.wait_for`; this is a caller-side
wait, not a claim that native Milvus work is cancelled.

Blocking CPU/HTTP/Milvus/SQLite work runs in `BoundedExecutor`
(`ThreadPoolExecutor` plus a `BoundedSemaphore` outstanding cap). A timed-out or
disconnected caller keeps its slot until the worker really finishes, so
abandoned native work is capped; a full executor returns `BusyError` instead of
queueing indefinitely. A separate admission semaphore returns the explicit
`busy` result when its bounded wait expires.

Archive status is derived from the real outcome and never assumed `ok`: `failed`
for embedding/model failure, missing or incompatible index, Milvus
unavailability, timeout, overload, invalid data, or a validation failure with no
verified hits; `incomplete` for an overfetch ceiling, partial validation, or hits
T10 cannot verify; `ok` otherwise. A complete empty page is `ok` and distinct
from a missing index. `UnsupportedInput` becomes `query_not_supported` and
`EmbeddingError` becomes `embedding_failed`; neither fails the request. Overall
status is `empty` only when both sources completed `ok` with no candidates, `ok`
when candidates exist and both sources are `ok`, `degraded` when candidates
survive a non-`ok` source, `incomplete` when none survive a non-`ok` source, and
`busy` on admission rejection. T11's GitHub 422 mapping stays
`failed`/`unavailable` and archive results still serve.

One explicit `LICENSE_FILTERS` table maps a typed licence to the T11 GitHub
keyword (`mit`, `apache-2.0`) and the T07/T10 SPDX ID (`MIT`, `Apache-2.0`);
unmappable values raise before either source runs. Language is passed to both
sources. After T12 fusion, a `license_conflict` card keeps the live licence and
drops its archive snippet/provenance (`archive=None`). Logging is one
`reporadar.hybrid` line with counts, statuses and duration only; the raw idea,
transcript, token and query embedding are never persisted or logged.

The service is constructed explicitly by its caller; app startup still does not
construct Milvus, embeddings or the archive store. Rollback is a code revert with
no migration or stored data; the `HYBRID_*` settings are inert without a caller.
Real-stack timing was not run (deferred to T26). See
[T13 evidence](../execution-plans/hybrid-search/T13_EVIDENCE.md) for the
tests-first record and limits.

## Fused pagination (T14, merged)

`app.services.fused_cursor.HybridPager(service, settings, *, now=None,
revalidate=None)` wraps the T13 service; construction requires a callable
`revalidate`. `async first_page(token, idea, *, account, page_size, generation,
language=None, license=None)` performs the normal hybrid search, stores one
bounded snapshot and returns its first `CursorPage`.
`next_page(*, account, idea, cursor, page_size, generation, language=None,
license=None)` pages the stored snapshot without calling either source again.

A snapshot holds at most `HYBRID_SNAPSHOT_MAX_CANDIDATES` (200) fused cards for
`HYBRID_CURSOR_TTL_SECONDS` (at most 300), and `page_size` must be 1-200.
`HYBRID_CURSOR_CACHE_SIZE` (256) bounds total snapshots and
`HYBRID_CURSOR_CACHE_PER_ACCOUNT` (8) bounds one account. A cursor is a URL-safe
HMAC-SHA256 token over the snapshot ID, account, HMAC-SHA256 idea/filter
digests (keyed by the signing key), model/ranking `generation` and expiry; it
contains no idea, transcript, query embedding or repository ID list. The same
idea and typed filters must be resubmitted on every page, and the caller must
pass the same `generation` value (the pinned model revision plus ranking
version). A tampered, cross-account/query/filter/model or out-of-range cursor
raises `CursorInvalid`; expiry, eviction or a process restart raises
`CursorExpired`, which means the client must start a fresh search. Later pages
call the required `revalidate` callable with their own window of stored cards
and serve only the returned repositories; pages may be short and a recovered
source never splices into an existing snapshot. `next_page` is synchronous
because that callable may block: T15 must call it off the event loop with the
request's remaining deadline and adapt fused cards to T10
`EligibilityService.check` input so a repository made private after the first
page is not served later.

Snapshots are single-process only: they do not survive a restart and are not
shared between API hosts, so the T14 cursor is not a multi-host cache. There is
no exact global total. `HYBRID_CURSOR_SIGNING_KEY` must be a random value of at
least 32 characters; an empty key refuses pager construction (fail closed).
Rollback is a code revert with no migration or stored data; the cursor settings
are inert without a caller. See
[T14 evidence](../execution-plans/hybrid-search/T14_EVIDENCE.md) for the
tests-first record and limits.

## Versioned hybrid API (T15, merged)

`app.api.archive.archive_router(settings, current, identity, hybrid)` adds
`POST /v1/projects/search` and `GET /v1/archive/status` to the existing app
factory. Both require the normal session guard and share the discovery rate
limit and body limit. Search accepts a 2-1000 character `idea`, `page_size`
1-50 (default 20), an optional bounded cursor and typed `language`/`license`
filters; unknown fields are rejected. It always runs both T13 sources and pages
only through the T14 `HybridPager`. Later pages run `next_page` through the T13
bounded executor with the remaining request deadline.

The injected `FusedRevalidator` adapts fused cards to T10
`EligibilityService.check`: archived cards become `{repo_id, revision,
chunk_id}` hits, live-only cards are freshly re-read through
`ArchiveGitHubReader.fetch_metadata` and passed as `live`, and only freshly
verified public/eligible repositories are served. A failed fresh read drops the
card (fail closed); stored snapshot metadata is never reused as the check.
Successful live-only reads are cached by numeric repository ID with an absolute
expiry of at most 15 minutes and a bounded size, so a warm later page performs
no HTTP. Cache misses are fetched with bounded concurrency and stop at the
remaining deadline minus a small margin; anything unverified is dropped, so a
slow source yields a short page instead of a timeout. Rechecks keep the
worker-only `ARCHIVE_GITHUB_TOKEN` reader because T10's archive path already
depends on it and it refuses end-user OAuth tokens. `generation` is the pinned
embedding manifest revision plus `keyword-first-v1` and must stay constant on
every page; the account is the authenticated numeric `github_id`.

Cards keep the legacy fields and add `sources`, `freshness`, `license`,
`license_conflict`, `matched_section`, `snippet`, `rank` and `rrf_score`; rank
scores are not percentages. Pages include `next_cursor`, `has_more`,
`total: null`, `degraded`, per-source health, `archive_as_of` and
`ranking_version`. Later pages repeat the first page's per-source health
because they never re-query either source. `ok`/`degraded`/`empty` are served;
`incomplete`, `busy`, timeout and unavailable are typed retryable errors;
invalid and expired cursors are typed client errors. `GET /v1/archive/status`
returns only sanitized lifecycle facts (no paths, tokens or exception text) and
never invents a last success. It reads the catalogue through a read-only SQLite
URI and never constructs or migrates `ArchiveStore`; a missing, unreadable or
wrong-schema catalogue reports `unknown` with null counts.

`app.services.hybrid_runtime.HybridRuntime` builds the model, Milvus, archive
store/reader and services on first use, never at import or boot. A successful
embedding adapter is retained across failed builds, and a failed build is cached
for `HYBRID_BUILD_RETRY_SECONDS` (default 30 s). The route waits at most
`HYBRID_BUILD_WAIT_SECONDS` (default 1 s) for the first build and otherwise
returns retryable `SEARCH_UNAVAILABLE` while the build continues. A missing
signing key or archive reader (`ARCHIVE_GITHUB_TOKEN`, catalogue) returns a
typed `SEARCH_UNAVAILABLE` while the legacy API keeps serving. If only the model
or Milvus is unavailable, the runtime serves a live-only target instead: live
GitHub results with the archive source reported `failed`/`unavailable` and the
page marked `degraded`. That target is reused for `HYBRID_BUILD_RETRY_SECONDS`;
then one request retries the full stack while others keep the live-only target,
and a recovered Milvus switches to full hybrid search (open cursors from the
live-only target then expire, so the client restarts the search). Real-stack behaviour
is verified by T26, not by these fake-only tests. Rollback is a code revert with
no migration or stored data. See
[T15 evidence](../execution-plans/hybrid-search/T15_EVIDENCE.md).

## Cross-layer hybrid integration lane (T26)

`backend/tests/test_hybrid_integration.py` is an opt-in lane that drives the real
archive worker, catalogue/content store, CPU Milvus collection, uvicorn-served
FastAPI app and real HTTP. Only upstream GitHub is a `MockTransport`, and
embeddings are deterministic fixtures that use the real manifest (384 dimensions,
unit-norm). It never downloads a model, calls GitHub or uses a GPU.

It needs the CPU Milvus stack from `infra/milvus/compose.yaml` and a private
`MILVUS_TOKEN`. From the repo root in Linux/WSL (the archive store needs POSIX
permissions):

```sh
cd infra/milvus
docker compose --env-file /path/to/private/milvus.env --profile cpu up -d --wait
cd ../..

export MILVUS_TOKEN="root:$(sed -n 's/^MILVUS_PASSWORD=//p' /path/to/private/milvus.env)"
export RUN_HYBRID_INTEGRATION=1
python -m pytest backend/tests/test_hybrid_integration.py -q

cd infra/milvus && docker compose --env-file /path/to/private/milvus.env down
```

Without `RUN_HYBRID_INTEGRATION=1` the six lane tests skip, so the default suite
is unchanged. The lane uses a fresh temp directory below the system temp root and
one uniquely named collection (`reporadar_t26_<32 hex>`); teardown drops only
that collection. `test_hybrid_cleanup.py` guards both rules in the default suite.
It takes about 10-17 s depending on cache warmth and needs roughly 7 GB free host RAM for
the CPU container. It is a local lane rather than a hosted CI job: a
`workflow_dispatch` job on a PR branch cannot be triggered before merge, and the
Milvus stack is heavy for a free runner.

The lane covers the mobile response contract, keyword ∪ vector union with
provenance labels, the exact keyword-first order, fused-cursor paging without
repeats or gaps, incomplete sources (`degraded` or `503 SEARCH_INCOMPLETE`, never
an empty success) and private-repository suppression that survives a server
restart. It
also found a real defect: a repeated search inside the visibility TTL served
reduced cached metadata, so archive-only cards lost their public fields and the
route returned 500. `EligibilityService` now keeps a bounded public card subset in
its cache (still no response bodies or README text). Real model quality, live
GitHub and GPU behaviour are out of scope. See
[T26 evidence](../execution-plans/hybrid-search/T26_EVIDENCE.md).

## Durable worker state (T17, merged)

Migration 4 adds `archive_runs`, `archive_partitions` and `archive_tasks` without
changing migrations 1-3. `app.services.archive_runs.RunStore` persists unique
`(kind, scheduled UTC instant)` runs, T16 partition records, page/stage/last-ID
checkpoints and retry counts/timestamps. Supply the original scheduled instant
on catch-up; daily privacy and weekly refresh use different kinds. T23 will
calculate those instants and install a scheduler; T17 installs nothing.

`claim` grants one catalogue-wide writer, `heartbeat` renews it and `release`
relinquishes it. The default lease is 300 seconds, bounded at 3,600. Callers must
renew before expiry; expired owners must claim again and receive a higher fence.
`add_split` validates and registers the entire T16 child set atomically, so a
crash cannot leave a parent with silently missing children. `checkpoint`
atomically updates page/stage and completion. `defer` persists the
retry timestamp; no sleep is performed. `completed_partitions` returns typed
completed intervals with their created/star restrictions, not a single maximum
pushed timestamp that could conceal gaps. A completed partition cannot reopen,
and a parent cannot complete while persisted children remain incomplete.

Pass the lease to T08 `publish_revision(..., lease=lease)` and
`reconcile(..., lease=lease)`. They check it inside each catalogue mutation and
before vector batches. A nonblocking OS lock (`catalogue.sqlite3.writer.lock`)
serializes vector operations across processes without a SQL transaction held
over network IO. Takeover can advance the fence while the old call finishes;
the successor must retry `WriterBusy` until that call releases the lock. An old
owner then fails activation/cleanup. The existing T09 command needs no new
argument: each publication/reconciliation automatically claims a temporary
lease and takes the same lock. It cannot bypass another active writer.

Use one Linux-native private catalogue path and the WAL-fixed worker runtime.
Never delete/replace the writer lock while workers run. Do not delete run rows:
the maximum fence is the sequence high-water mark; future T20 history retention
must preserve that high-water mark before purging history. No retention or
scheduler is implemented here. Migration rollback and crash limits are in
[T17 evidence](../execution-plans/hybrid-search/T17_EVIDENCE.md).


A timed-out Milvus request can finish after its client process exits. Publication
therefore persists a digest of the complete vector payload before sending it;
retries for the same revision must use identical payloads, including scalar
metadata. It stores no vector values in the task ledger. Activation checks that
identity, and cleanup records intent before deleting. Every cleanup leaves a content-free revision quarantine after it removes the
old content rows, including successful calls: SDK retries can hide an earlier
ambiguous request. This prevents delayed requests from overwriting a new payload or
removing newly active vectors with reused IDs. Same-revision scalar updates are
refused in T17; T19 must provide a safe generation/recovery protocol for them.
Quarantine recovery is an explicit future operator action, not an automatic
expiry. Stop all writers and drain old-version in-flight calls before upgrading.
