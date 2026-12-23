# Project Tracker

## Dependency security remediation and PR delivery - 2026-10-24

User request (verbatim): "merge both the pr s to main then"

Plan: retain useful search PR #10; fix inherited Python advisories and verify a scoped Expo CLI Zod 4 migration with tests first on a separate main-based branch. Preserve security/coverage/review gates and unrelated workspace work. Review and merge the remediation PR only after local checks and exact-head CI pass, then update/review/merge PRs #10 and #11 against current main.

Dependency delivery complete: [PR #12](https://github.com/SumukhaK/open-source-projectFinder/pull/12) merged as be74b1a3b5f3a583787f1d40d62b627881bca005 after independent review of 163e77deb6542d5adc128ed8a49dcf5d543d7388 and passing [CI 40083752223](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40083752223). The bounded-array regression failed with 1,001 issues before the scoped Zod upgrade and passes with one rejection afterward; actual Expo plugin/output/MCP schema compatibility tests pass. Verification: 32 backend/policy tests (93.7% combined coverage, 87.5% branches), 29 mobile unit tests plus the real-HTTP auth E2E, lint/type/format/Bandit, deterministic asset generation and Android/iOS/web exports passed. Python audit reports no known vulnerabilities; npm passes the unchanged policy with only the pre-existing node-forge exception. No new exceptions were added. Native-device and authenticated live-GitHub search checks remain outside this tooling change.

## P2 mobile discovery foundation - 2026-11-03

User request (verbatim):

```text
Deliver prerequisite P2 only: the mobile discovery foundation described in
execution-plans/hybrid-search/READINESS.md ("Mobile discovery foundation", P2). This is NOT T24;
do not call /v1 or change hybrid code. Follow AGENTS.md and execution-plans/hybrid-search/EXECUTION_GUIDE.md
(tests first, Ponytail discipline, one PR, stop for review).

Context (verify, don't assume):
- Fetch origin/main (at or after 783288d) and create codex/mobile-discovery-foundation FROM it; record the base SHA.
- Main's mobile app (Expo 57 / RN 0.86 / TypeScript / zod) has only auth and branding features. Follow
  mobile/README.md structure rules: new code goes in src/features/discovery (+ src/config/discovery.ts);
  shared code must not import features; compose at src/app; no feature-to-feature imports.
- Backend contract to consume (already merged, unchanged): authenticated POST /projects/search
  (idea 2-1000 chars, page 1-50, per_page 1-100, sort stars|forks|updated, order asc|desc; returns items,
  total, incomplete, page, per_page, sort, order, source), GET /projects/{owner}/{name},
  GET /favourites, PUT and DELETE /favourites/{owner}/{name}. Read backend/app/discovery.py for exact shapes.
- An older uncommitted WIP may exist in the operator checkout on branch improved-search-endpoint
  (mobile/src/features/discovery/, mobile/src/config/discovery.ts, mobile/tests/discovery*.tsx). You may use it
  as reference only. Re-derive against current main, re-test everything, and do not copy unreviewed files blind.

Build (minimum complete):
- ONE discovery transport module (for example src/features/discovery/api/discovery.ts) that all search, details
  and favourites calls go through, reusing the auth feature's session token and API error conventions, with
  zod-validated responses and the existing request timeout. Keep it isolated so T24 can swap search to
  /v1/projects/search by changing this module plus its types.
- Search screen: idea input, submit, a results list (name, description, stars, language, licence),
  "load more" by page, and explicit states for loading, empty, `incomplete` ("results may be partial",
  never shown as "no matches"), rate-limited (honour Retry-After), unauthorised (back to sign-in) and generic
  errors.
- Details view and favourite toggle backed by the favourites routes.
- Account-scoped local cache of the last results and favourites via the existing storage pattern. Cleared on
  logout and account switch. Never persist raw ideas/query history beyond the current screen state.
- Wire it into src/app behind sign-in. Do not rewrite auth or branding.

Tests (RED first, jest + existing test setup): transport request/response parsing and zod rejection of bad
payloads; search success/empty/incomplete/429/401/network error; pagination; favourite add/remove with
optimistic rollback on failure; cache isolation per account and clearing on logout; no idea text written to
storage. Then GREEN; run npm test (with coverage gate), npm run typecheck, npm run lint, npx expo-doctor,
npx expo export --platform all, git diff --check and secret inspection. Do not lower coverage or lint gates
or add audit exceptions.

Do not: call /v1 or touch backend hybrid code (T24/T25); add a source/mode selector; ship worker credentials
or GitHub tokens in app config; add paid services; claim device/OAuth runs you did not do (mark them blocked).

Docs: update mobile/README.md architecture list, READINESS.md P2 row and TRACKER.md blockers to
"Awaiting review" with PR link and evidence. Push one PR against main, wait for green CI, report the PR URL,
full head SHA and verification/limits, and stop. Never merge, approve or write a review marker.
```

Plan: create `codex/mobile-discovery-foundation` from `783288dc6632ab0044bd49b130d023035cc96554`; write failing jest tests for the transport, search states, pagination, favourites rollback, cache isolation/clearing and idea non-persistence; implement `src/config/discovery.ts`, one zod-validated transport, account-scoped AsyncStorage cache, discovery screens, and an additive signed-in render hook in `AuthScreen`; compose the feature in `src/app`; then run mobile tests/coverage, typecheck, lint, Expo doctor/export, whitespace and secret checks; update README/READINESS/TRACKER and open one PR for review only.

Status: **Merged** via [PR #53](https://github.com/SumukhaK/open-source-projectFinder/pull/53) as `1a67d63` (2026-11-03) after review fixes in `3aa190b`; T24 is unblocked. The merged legacy item payload has no licence field, so the UI shows “Licence not reported” rather than inventing a licence. No `/v1` call, backend hybrid change, source selector or credential was added. Device, simulator and live OAuth/GitHub-search checks remain blocked.

## Current state
Core idea received on 2026-10-02. Project name: RepoRadar. Repository: SumukhaK/open-source-projectFinder (private initially). Confirmed stack: Python FastAPI, React mobile client, Milvus, GitHub Search API. Detailed brainstorming remains pending.

## Workflow preparation
- [x] Read Karpathy guidelines and extract additional reusable engineering instructions.
- [x] Create AGENTS.md.
- [x] Preserve the initial workflow prompt below.
- [x] Receive the project-specific prompt (recorded below). Brainstorming continues feature by feature; detailed requests are recorded in each feature section.
- [x] Extract technical requirements, scope, decisions, and unresolved questions (REQUIREMENTS.md, SCOPE.md and the feature sections below).
- [x] Define feature phases, dependencies, acceptance criteria, and verification checks for each delivered feature and the hybrid-search handbook.
- [x] Create README.md with planned architecture and selected tools, REQUIREMENTS.md, and SCOPE.md.
- [x] Establish the GitHub repository identity and initialize the repository.
- [ ] Implement features through TDD, feature branches, pull requests, review, and merge (ongoing; PRs #1-#13 delivered this way).

## Feature phase tracking
Populate after project scope is established. For each feature record phase, status (planned / in progress / in review / blocked / complete), dependencies, acceptance criteria, tests and results, branch, PR, and documentation updates. Record blockers and unresolved questions explicitly.

## Initial workflow prompt (verbatim)

```text
here are some common instruction i use every time i build a project with AI. read them most of them are inspired from karpathy-guidelines u already inherited, so add whats missed out. once im done brainstorming project  idea end to end i shall give you project specific prompt instructions.

 you act like a a senior software architect, go through this prompt and extract whats suitable for agent.md from them and add them there and take rest of the informations as project requirements and implementation guidelines. once done reading, analyse it deeply, plan the project and features to implement in each phases of the project and record them in a md file in project folder and update them as we accomplish implemntation of each phases. record this initial prompt as well in that tracker md. update the project readme with a high level of architecture diagram of what we are planning to do and update the same readme with short details as we implement each phase succesfully. Think and analyse before acting, read the existing code before making edits or updates. if there s a bug, read the code, understand and then plan before fixing it. fixing one bug should not break existing and working parts of the project. Create a remote repo in my github with a readme file and push code feature by feature by creating branches and merge them once its reviewed by you. In project readme, keep high level architecure diagram, project s brief descrption, tools and libraries used. Create a separate readme for project requirement in techincal terms and a separate readme for explaining the project and its scope to non technical people, another tracker file where you mention the planned phases of this multi agent system and put tracker with them to mark it for update as we continue to execute the project.

use TDD, write unit tests before writing actaul code. divide tasks into features and write code accordingly and push them to git with approriate commmit messages. each feature should first open a PR in git. Review the code and merge if its fine, if it changes the status to "Request changes" act on them accordingly. also the code should be simple, human readable and human understandable format. do not assume anything, do not make up anything. ask if confused. keep all the api keys and sensitive data in env and do not push them. keep all configurations related settings in one file and at one place.
```

## Project-specific prompt
```text
feel free to create a remote git repo with the name "open-source-projectFinder" or come up with some cool nickname for the project and use it as github project. we are going to build an AI driven backend and a front end mobile app in react for it as a client. our ultimate goal is to let user share their project idea using voice or text using app, backend will go through github public repo s to see if similiar idea is already implemented. we are going to use milvus vector db to store massive data we download from git periodically and also use github search api to give hybrid search advantage to our users. this is the core idea, details i will share later, use this to plan folder structures withinh the laptop file system and git repo and add a project level readme, figure out a catchy name and push the empty project repo to github. we will stick with python fast api s for backend
```

## Preliminary phases (revise after brainstorming)

| Phase | Features | Status | Verification |
| --- | --- | --- | --- |
| 0 | Repository, folder scaffold, architecture and scope documents | Complete | Diff reviewed; secret exclusions verified; pushed scaffold PR #1; GitGuardian check passed |
| 1 | Finalize requirements, API contract, providers and evaluation criteria | In progress | Hybrid contract proposed in execution-plans/hybrid-search; T00 merged; eight operator decisions (D1-D8) approved |
| 2 | Text idea submission and GitHub search baseline | Complete | Backend keyword search, details and favourites merged (#9, #10, plus fixes below); mobile discovery UI merged (#53) |
| 3 | Periodic ingestion, embeddings and Milvus index | In progress: T01-T09 and T16-T18 merged (T18 real 1k run: 206 published, PR #81); T19 merged (T19a publication generations PR #83; T19b manual capped refresh PR #87); T20-T23 merged (retirement, backup, restore, scheduling) | Repeatable ingestion, deduplication, updates and retrieval checks |
| 4 | Hybrid retrieval, ranking and AI similarity explanations | In progress: T10-T15 merged; T27 Part A (query set and evaluation tool) merged, Part B merged (#119); D8 option A keyword-first ranking (#125) and option B gate (#121) merged | Agreed relevance evaluation, provenance and failure handling |
| 5 | Mobile text discovery flow | In progress: P2 foundation, T24 v1 contract and T25 combined results merged; T26 real-HTTP integration lane merged (PR #111) | Client tests and end-to-end submission/results verification |
| 6 | Voice assistant: hold-to-talk input, grounded LLM summary, spoken reply | In progress: plan agreed 2026-11-05; P3 Home/Profile navigation merged (#62); V1a backend transcription merged (#65); V0 LLM profiles and eval harness merged (#63); V1b mobile voice input merged (#69, device check open); V2a grounded summary route (#68) and V2b summary card (#71) merged; V3a speech route (#74) and V3b spoken summary (#73) merged; real-phone device check deferred to T30 U16 (owner manual test); V4 conditional ([voice tracker](execution-plans/voice-assistant/TRACKER.md)) | Voice-to-search flow, grounding evals, privacy/error behaviour and device checks |
| 7 | Scale validation and deployment readiness | In progress: T28 merged (T28a at the 204-repository corpus, T30 U22 re-measure recorded); D8 bound approved (hybrid p95 ≤ 7 s at concurrency 1, measured 6.6 s); T29a merged (operator handbook); T29b merged (capacity limits, real restore rehearsal; rollout recommendation approved by the owner 2026-11-16); T28b 10k deferred by the owner; T30 upkeep backlog open | Agreed performance, reliability and deployment checks; rollout recommendation is T29b |

These phases are provisional. The mobile foundation and authentication now have installed dependencies and application code. React Native with Expo is now selected for the mobile branding foundation. Future feature entries must record branches, PRs, test results and documentation changes.


## Phase 0 review record
Branch: chore/project-scaffold. PR: https://github.com/SumukhaK/open-source-projectFinder/pull/1. Reviewed documentation and directory boundaries; no application tests apply to this documentation-only scaffold. Verified environment files are ignored and no runtime secrets are tracked. Merge follows final whitespace validation and remote checks.

## Branding decision - 2026-10-02

User selection: Bracket Navigator. Saved the chosen concept board and documented the blue/navy direction, dark/light modes, and platform-specific launch/icon requirements in docs/BRANDING.md. Branch: docs/bracket-navigator-brand. Decision and reference preservation complete; production exports and mobile integration remain part of the mobile phase. Verification: reviewed concept and documentation, confirmed reference file exists, and checked diff whitespace. No application tests apply to this asset/documentation update.

User follow-up: 'and use app icon bracket navigator as loading animation throughout the app'. Added the shared loading requirement to technical requirements and branding guidance. Proposed motion: stationary brackets with a gently moving needle; final timing and reusable mobile component remain pending. PR: https://github.com/SumukhaK/open-source-projectFinder/pull/2.

## Mobile branding implementation - 2026-10-02

User authorization: "go ahead and build it and push it to git. open PR, review it yourself and then merge".
Architecture follow-up: "use Bulletproof React  architecture guide on the app side".

Branch: feat/mobile-branding. Scope: mobile foundation only; search and voice functionality remain pending.

- [x] Adapt Bulletproof React structure for React Native and Expo.
- [x] Write theme and loader tests before implementation; confirm missing modules fail the initial test run.
- [x] Implement shared vector geometry and generate iOS light/dark/tinted and Android adaptive/monochrome exports.
- [x] Configure native themed splash and minimal iOS launch background without artificial delay.
- [x] Implement saved appearance settings and accessible loader with Reduce Motion and cleanup.
- [x] Add a working branding preview screen and screen interaction test.
- [x] Run tests (8 passing), typecheck, lint, Expo diagnostics (21/21), and iOS/Android/web bundle exports.
- [x] Inspect the browser preview at phone width; theme switching and loader toggle work.
- [x] Complete final checks after accessibility review correction; open and review PR #3.
- Delivery PR: https://github.com/SumukhaK/open-source-projectFinder/pull/3 (merge status tracked on GitHub).
- [ ] Validate native release launch screens, icons and accessibility on physical iOS/Android devices.

No backend endpoints, artificial searches or voice permissions were introduced. Native builds need signing and store identifiers to be configured later. The npm audit reports 13 inherited Expo tooling advisories (9 moderate, 4 high), rooted in uuid and node-forge. A current patched node-forge release was unavailable at inspection; the suggested forced Expo downgrade would break SDK compatibility. Dependency findings are recorded as outstanding rather than claiming a clean audit.

Final review: corrected radio checked-state accessibility, centralized on-accent colors, and removed generated SVG whitespace. Confirmed 8 passing tests, clean type/lint checks, and successful cross-platform exports. Browser validation confirms restored appearance and checked state after reload. No unresolved code-review findings; native device checks and dependency advisories remain recorded above.

## Architecture diagram readability - 2026-10-02

User requested a minimal background-matched diagram and asked for an issue only if its five-minute closure was guaranteed to earn a GitHub achievement. Badge eligibility could not be guaranteed. The user subsequently requested issue opening and closing anyway; opened issue #5 and linked its fix to PR #4.

Replaced the README diagram presentation with neutral light/dark SVG variants, preserving the same logical architecture and its editable Mermaid source. Added future styling guidance to AGENTS.md and docs/DIAGRAMS.md. Validation: XML parsing, review of flow and labels, visual inspection of both theme variants, and diff whitespace checks. No runtime behavior changes or application tests are needed.

## GitHub authentication - 2026-10-02

Original request: "okay then, plan this from end to end. start implementing back end first and always run the tests before and after implemntation for confirmations, implement rate limiter and incremental time retries to keep it safe from attacks. once back end implementation is done plan a simple ui page and implement front end , unit tests first agan. and finally test it end to end"

Branch: feat/github-auth. Existing mobile baseline: 8 tests pass. Backend has no existing executable tests.

- [x] Backend TDD: OAuth state and PKCE, expiring one-use handoff, identity upsert, encrypted GitHub credentials, hashed revocable app sessions.
- [x] Persistent per-IP rate limits, bounded incremental retry on safe GitHub identity reads, explicit failures and provider timeouts.
- [x] Backend integration tests cover successful signup/login/logout, replay, expiry, bad proof and throttling before mobile work.
- [x] Mobile TDD: single GitHub sign-in page, browser authorization, secure native session persistence, session restore and logout, branded pending/error states.
- [x] Cross-layer automated flow and mobile checks; live GitHub and physical-device validation require OAuth registration/development builds.
- [x] Documentation and self-review; PR #6 opened. Remote check/merge status is recorded on the linked PR.

Authentication uses no private-repository permission. GitHub credentials stay encrypted on the server; the mobile receives a separate RepoRadar session. SQLite is the initial persistent store on one deployment host; distributed deployment needs shared database/rate-limit infrastructure. Authorization-code exchanges are never blindly retried because the code may already be consumed; safe identity reads retry transient errors with bounded exponential delay and jitter. Rate limiting reduces abuse but is not a substitute for infrastructure DDoS protection.

Verification: backend tests fail before implementation, then 11 pass; existing mobile baseline 8 pass, new auth tests fail before implementation, then 18 mobile tests pass including the real HTTP UI/backend/SQLite flow. Typecheck passes after correcting a test enum type. Added backend lint/format checks and cross-layer CI. Self-review preserves appearance controls, enforces callback/authorization destinations and tests atomic consumption/persistent limits. Live GitHub and physical-device verification remain pending credentials/native builds. Provider refresh remains a search-phase responsibility; app sessions expire no later than reported provider expiry.

Final checks: 11 backend tests and 18 mobile tests pass, including cross-layer HTTP. Typecheck and lint pass; Android/iOS/web exports succeed. User confirmed OAuth app is not yet registered; live GitHub authorization remains pending setup. UI plan: branded heading, one GitHub action, accessible pending/error status, saved appearance controls, and a simple signed-in account/sign-out page.

Review correction: a failing regression test reproduced early retries for GitHub 429 responses with no timing headers. Corrected the policy to fail immediately, respecting GitHub's minimum wait; centralized provider retry/timeout and body-size settings. Backend tests now total 11 passing. Expo diagnostics: 21/21 checks pass. Browser review confirms readable branded dark-theme login and working appearance controls. User registered the OAuth app in Firefox. Verified backend/.env loads both locally entered OAuth credentials, a valid encryption key and correct callback/allowlist; no secret values displayed or tracked.

Delivery: https://github.com/SumukhaK/open-source-projectFinder/pull/6. Self-review found no unresolved implementation findings after the retry regression correction. CI gates the merge; live OAuth browser/native device validation remains separate from the simulated-provider automated flow.

## Quality pipeline phase - 2026-10-02

Original request: "okay i just mentioned the stack i knew, u check whats standard for the tech stack we are using and use open source free tools to implement them, no api key insertions or paid tools. plan it and implement it as next phase before we move forward"

Branch: chore/quality-pipeline. Scope: strengthen validation and review-controlled delivery before product features. No manually configured API keys or paid scanner services. GitHub Actions uses its built-in short-lived token only for checkout and explicitly dispatched reviewed merges. Hosted runner usage remains subject to the account's included quota; no paid plan changes.

1. Measure existing backend/mobile tests and coverage; choose realistic explicit gates.
2. Add free Python/TypeScript SAST, dependency auditing with reviewed expiring exceptions, and full-history secret scanning. Fail scanner/tool errors.
3. Consolidate CI into parallel jobs with an always-running final quality gate, bounded timeouts, pinned tooling and concise report artifacts.
4. Add safe local crash capture/recovery and regression tests; no external telemetry service or credentials.
5. Add a manually dispatched merge workflow that verifies my recorded review against the exact PR head and successful CI; reject stale reviews, drafts, foreign branches and failures.
6. Verify scanners reject deliberately unsafe disposable fixtures, test policy failures, run all checks before/after, open PR, self-review and merge only when green.

- [x] Baseline and gates
- [x] Security and dependency checks
- [x] Crash handling and tests
- [x] CI and reviewed merge workflow
- [x] Local/remote verification and pipeline delivery (PR #7); guarded merge integration exercise tracked below

A coverage percentage alone does not prove correctness. Native release builds and centralized runtime crash aggregation remain deployment-phase work; this phase must not invent hosting, credentials or signing configuration.

User cost/reasoning preference: "one more suggestion, when u think please switch to as high efforts as possible and while implemnting u can switch back to lower efforts"; "within the allowed limits of my subsciption, dont pile up usage bill". Saved reusable preferences in AGENTS.md; no paid services, plan upgrades or extra model runs.

Baseline 11 backend/18 mobile tests passed. New merge/audit/crash/table-boundary tests failed before implementation. Local verification now passes 19 backend/policy and 27 mobile tests, approximately 92.4% backend combined coverage / 85.5% branches and 95.3% mobile statements / 82.3% branches. Patched cryptography, UUID and isolated build tools; no Python dependency findings remain. One node-forge tooling advisory is accepted exactly until 2026-11-01, not silently ignored. All recommended TypeScript security rules remain enabled. Negative fixtures confirm scanners reject unsafe patterns and redact synthetic secrets. All remote checks passed on PR #7 and the reviewed implementation was merged. Evidence: https://github.com/SumukhaK/open-source-projectFinder/actions/runs/36991276218. This documentation PR exercises the default-branch reviewed-merge workflow; its live result is recorded in GitHub Actions and the PR merge status, rather than asserted before execution.


## Discovery pages and APIs - 2026-10-02

Original request: "homepage of mobile app will have 2 options at bottom navigation bar one is called home, which will have floating action button that opens a text field for user to input their project idea or on long click of fab it starts listening for user's voice input. it will listen as long as user press and hold the button. and once we have data from backend home page will be populated with the list of data we got or show an meage saying no matching projects found.
second tab is named profile, when user clicks it takes them to something like a setting screen, where at the top it will have user's logged in github s dp (if we can fetch it from github api) and their username below it, then we will have favourite option in which we will show list of repo s user listed as favourite in our app. user seraches for repo via text or voice based description in home page and they can heart repos if it intrests them, we show them here. they can uncheck to remove it from the fav list.
whether user clicks on a project from home page search result or clicks on favourite project, we will have peoject details screen where it shows project title and below it author/authors names and to its right number ofd stars it has below it the banner image of the project, after the banner About , releases, languages and then load the project readme, show contributors at the bottom. this is vague idea, use proper design tools, well define spacing between the items think it like a senior designer and come up with page designs which is neat, minimal, intutive and informative. feel free to design and implement the back end apis that supports these pages as well."

User confirmed: live GitHub search first, Milvus ingestion/semantic search next.

- [x] Backend: authenticated public-only search/details, per-user persisted favourites, validation/rate limiting and bounded provider reads; failing tests first.
- [ ] Mobile: Home/Profile navigation, search composer/results/empty/error states, favourites and details; tests first, safe README presentation.
- [ ] Voice: ~~native speech recognition, no paid transcription keys~~ superseded on 2026-11-05 by the [voice assistant plan](execution-plans/voice-assistant/README.md) (Deepgram via the backend, with consent). Still required: hold/release/permission races, background cleanup, editable transcript, no audio persistence.
- [ ] Design verification: actual mobile-sized light/dark browser previews, safe areas, 48-point controls, spacing/type hierarchy, accessible labels; native device limitations recorded.
- [ ] Delivery: full quality gates, self-review and feature PR merges.

Design: 8-point spacing grid; 20-point screen padding; 16-point card padding; 16-point body/24 line height; 28-point page headings; 56-point FAB above bottom safe area. Owner is displayed as maintainer, not an invented author list. Missing banner uses branded repository preview, optional GitHub sections have explicit empty states. Search is keyword-based and is not described as AI similarity until Milvus is implemented. Native speech requires development builds; platform services may process speech according to device settings.

Scope update: user requested UI and frontend/backend GitHub API integration only; search feature tests, relevance validation and live search execution are deferred. Favourites, details and safety tests remain in scope.

Backend validation: 32 Python tests pass; 93.7% combined coverage and 87.5% branches, clean Bandit and Ruff. Tests cover favourites isolation/idempotency/limits, optional detail omissions, invalid/private/missing repos, request limits and provider failure/retry behavior. Search-specific feature tests and live search were deliberately not run.

## Standalone GitHub search improvements - 2026-10-13

Original review request (verbatim):

```text
okay, now based on the plan, verify the test cases written by the cline. analyse, think, read beofre making any changes
```

Authorization to change the tests (verbatim):

```text
sure, start changing as u propsed
```

Continuation (verbatim):

```text
continue from where u left off
```

Scope: strengthen the Phase 1 search tests before reviewing or changing the endpoint implementation. Preserve the existing favourites/details tests, restore the deleted discovery protection test, and leave unrelated backend/mobile work intact. Branch: `improved-search-endpoint`. Semantic search and combining retrieval results remain separate planned work.

| Phase / feature | Status | Dependencies and verification criteria |
| --- | --- | --- |
| Phase 1: test contract and regression coverage | Complete (RED verified locally) | Assertions cover actual outbound GitHub parameters, effective metadata, configured defaults, exact input/query boundaries, valid/invalid pagination, public scope, authentication, throttling, body limits and provider failures. Reviewed the test diff, confirmed mutation detection and recorded the current endpoint failures below. No endpoint or delivery phase is marked complete. |
| Phase 1: endpoint implementation review and corrections | Complete (verified locally) | Corrected configured defaults, sorting, query/pagination validation and search response limits. All 94 backend/policy tests, coverage gates, Ruff and Bandit pass. |
| Phase 1: PR review and delivery | Blocked (dependency audit); [PR #10](https://github.com/SumukhaK/open-source-projectFinder/pull/10) remains open | Only this feature is committed. Independent backend review found no blocking findings. Required CI rejects two tooling advisories without available fixes; the user chose to keep the gate unchanged and leave the PR open. No merge workflow was dispatched. |
| Phase 2: qualifiers and quoted phrases | Planned | Decide the explicit advanced-query input contract and conflicts with mandatory public scope before adding tests or implementation. Preserve ordinary idea normalization. |
| Phase 3: Boolean expressions | Planned | Depends on Phase 2. Preserve expression meaning, enforce GitHub's operator budget and public-only policy. |

Phase 1 decisions and acceptance criteria:
- Existing `idea` normalization, public-only/unarchived qualifiers and the six-keyword adapter remain unchanged. Keep existing response fields and verify supplied pagination/sorting metadata values.
- Optional `per_page` accepts 1-100; omission uses central `Settings.search_page_size`, whose existing default is 20. Explicit values override the configured default.
- Supported explicit sorts are `stars`, `forks` and `updated`. Omission means best match and omits upstream `sort` and `order`; an order supplied without a sort is accepted but has no upstream effect. Sorting uses `desc` by default and forwards explicit `asc`/`desc`.
- Preserve the existing page range 1-50. Additionally reject pages whose starting offset is at least 1,000, using the effective page size; a partial final page starting below 1,000 remains valid.
- Validate 255/256/257 characters of retained keyword text, including spaces, separately from the raw idea's 1,000-character maximum. Qualifiers do not count against the keyword limit. Reject invalid input before calling GitHub; do not silently truncate keywords.
- Provider failure is an error, not an empty successful result. Preserve GitHub's incomplete-result flag and defensively omit nonpublic items.

Baseline verification: the reviewed discovery file had 13 passing tests and one failure caused by an undefined variable in the forwarding test; Ruff reported four errors. In-memory mutations showed that the old feature tests survived disabled length validation, ignored page size/sort/order and incorrect metadata. Verification results after the test changes will be recorded below. No live GitHub search, implementation approval, PR or merge is claimed at this stage.

Changes: repaired parameter inspection with HTTPX's `URL.params`, replaced permissive status-only checks with contract assertions and independent parameterized cases, removed redundant direct Pydantic checks, restored discovery throttling/body-limit coverage and added search-specific authentication/failure/public-scope checks. Default descending order may be omitted upstream because GitHub already defaults to `desc`; an empty parameter is not equivalent to omission.

Final verification: `python -m pytest backend/tests scripts/tests -q --tb=short` with a unique ignored workspace temporary directory reported **79 passed, 12 failed, one pre-existing Starlette/httpx deprecation warning** in 33.20 seconds. The discovery file accounts for 64 cases: 52 passed and 12 failed; all other backend/policy tests passed. No cases were skipped or marked as expected failures. All failures were assertions against current endpoint behavior, rather than broken test code:

- Five sorting cases expose empty upstream `sort`/`order` parameters or missing effective descending order.
- Two configured-default cases expose the hardcoded page size of 20.
- Three explicit pagination cases expose missing rejection of page offsets at or beyond 1,000.
- Two combined configuration/pagination cases expose the same defects when the page size is omitted.

The tests detected all five targeted in-memory mutations (disabled query length validation, ignored page size, ignored sort, ignored order, incorrect response metadata), after each corresponding unmodified baseline passed. `ruff check backend/app backend/tests`, Ruff format checks on those paths and `git diff --check` passed. The existing endpoint source hash remained unchanged (`985B8307B144790C3B691068AF03D125507502A54D5A3B2D9FF5AA7371E1392C`). Existing favourites/details checks were preserved, and the restored protection checks passed. Documentation distinguishes this verified RED stage from a completed endpoint. Live GitHub, advanced query phases and mobile checks were not run; there is no PR, merge or implementation approval for this work yet.

### Backend implementation and delivery authorization

User request (verbatim):

```text
now first review the backend code written as per the specs agreed , then plan for changes necessary, re write the code wherever necessary , run the tests and then raise a PR, review it and then merge it
```

Review findings:
1. Hardcoded `Idea.per_page=20` bypasses the configured default used by existing clients.
2. `sort="relevance"` is an invalid default under the model's own validator. Passing `None` values to HTTPX serializes empty query parameters; descending order is also sent empty, and order is forwarded without a sort.
3. Page validation is independent of the effective page size and permits requests outside GitHub's 1,000-result window.
4. Overlong keywords are truncated immediately before rejection, and the error misleadingly asks for keywords instead of describing the length limit.
5. The general 512 KiB provider response limit can reject ordinary 100-result pages. A single public GitHub `fastapi` search returned 100 items in 568,754 bytes, above the current 524,288-byte limit. No provider credentials or repository payloads were printed or saved.

Correction plan, in order:
- Add failing regressions for effective order metadata, clear query-limit errors, optional null controls and full/oversized search-response payloads. Preserve the previously verified 12 failing cases.
- Represent unset page size and sort explicitly with valid optional types; enumerate accepted sort/order values. Omitted or null page size uses the configured default; omitted or null sort means best match. Best match reports effective descending order even when an ignored ascending order was supplied.
- Validate the starting offset with the effective page size, reject overlong retained keyword text without truncation, and build provider parameters with sorting keys only when a sort is active.
- Add centralized `max_github_search_response` (default 1 MiB, configurable 1 KiB-2 MiB) and pass that budget explicitly through the existing provider read interface. Retain the general 512 KiB default for other GitHub reads and the existing timeout/retry behavior.
- Run the full backend/policy tests with coverage, the coverage gate, tracked-file Ruff checks and Bandit. Review the scoped diff and stage only search source/tests and their documentation; exclude unrelated mobile work and untracked scratch scripts.
- Push the existing `improved-search-endpoint` feature branch, open the PR, attach it to this task, review its exact commit and address findings. Record the repository's exact-head review marker only after review, wait for all required quality checks, and use the reviewed-merge workflow without bypassing protections.

Dependencies and limits: no new library, credentials, paid service or schema migration is needed. Main was verified at `2237c7e5241a698258a28952150194b943d616b0`; an active `protect-main` ruleset and the reviewed-merge workflow apply. Advanced-query parsing, semantic search and mobile work remain outside this feature. Architecture components are unchanged, so no diagram update is required.

Implementation verification: the additional regressions produced **50 passed and 17 failed** discovery cases before the correction, then **67 passed** afterward. The full backend/policy suite reports **94 passed**, with **97.0% combined coverage and 93.0% branch coverage**, passing the repository's coverage gate. Tracked Python files pass Ruff lint and formatting, backend application code passes Bandit, and the staged Gitleaks scan finds no leaks. The existing Starlette/httpx deprecation warning remains. The test HTTP provider exercises the real application/session/store path; the public payload-size check does not establish a live authenticated application search or native-device validation. [PR #10](https://github.com/SumukhaK/open-source-projectFinder/pull/10) is the delivery record; exact-head review, required CI and the reviewed-merge result are recorded there and in GitHub Actions rather than asserted before execution.

CI blocker: [run 38425124561](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/38425124561) passed backend, mobile/E2E/platform exports and secret checks, but the dependency audit rejected newly reviewed advisories for [braces 3.0.3 / GHSA-vfj7-8cjw-p6xm](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm) and [sprintf-js 1.0.3 / GHSA-hp3w-g68c-fv3c](https://github.com/advisories/GHSA-hp3w-g68c-fv3c). GitHub's advisory database lists no patched releases, and npm's latest releases are still affected (3.0.3 and 1.1.3). The committed lock traces braces through Jest and Expo/React Native Metro file matching, and sprintf-js through Jest coverage configuration's js-yaml/argparse path. These advisories remain unresolved; no vulnerable package is described as patched.

Delivery decision: automatic approval review rejected committing/pushing proposed short-lived exact-version exceptions because explicit authorization to weaken the dependency gate was absent. The user then chose, verbatim: **"Keep the gate unchanged; leave PR open (Recommended)"**. The uncommitted exception proposal was removed. Scanner execution, policy, thresholds and mobile dependencies remain unchanged. PR #10 stays open without merging; resolving the advisories compatibly, passing required CI and reviewing the resulting exact head are prerequisites to any future merge. Unrelated local mobile work is preserved.


## Hybrid search execution handbook - 2026-10-24

Original request (verbatim):

```text
now , we will be using deepseek flash v4 available on open code to implemnt this plan, so what u should do is dicide this plan into smaller executable plans, write anothe detailed doc that invloves prompt for execution that explains what to do, what counts as acceptable right solution, what not to do, include a tracker option to mark each tasks as done when its accepted via code review.  include this instruction in each task, deepseek shouldcut a branch from main, execute plan there, raise PR and wait for review. TDD approach for coding so tests first then actaul code. use ponytail and other coding plugins to plan the task with detaile instruction, so codes are minimal, human readable and underestandable, follow lint and other coding discipline. add all these docs on main branch under a newly created folder and push it on main repo as well
```

Scope: publish the existing proposed hybrid/archive architecture plus portable OpenCode execution prompts in [execution-plans/hybrid-search](execution-plans/hybrid-search/README.md). No archive implementation, provider/model configuration, model download or scheduler activation is included. Confirmed requirements and earlier project prompts are retained in [REQUEST](execution-plans/hybrid-search/REQUEST.md); policy recommendations remain pending explicit decisions.

| Phase / feature | Status | Verification / acceptance |
| --- | --- | --- |
| Handbook authoring | Complete; merged as `2e4a9ff` via PR #11 (reviewed head `5cba2a4`, [CI 40084144348](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40084144348)) | Static checks passed for 37 Markdown files, 30 required task workflows, 289 local links/anchors, dependency ordering and both diagram themes. Independent review found one missing T17 dependency on T08 publication; it was added to the task and tracker. [PR #11](https://github.com/SumukhaK/open-source-projectFinder/pull/11) and its current-head review/checks are authoritative for publication status. |
| T00 readiness | Complete (accepted and merged as `6dc4233`) | [PR #13](https://github.com/SumukhaK/open-source-projectFinder/pull/13) on base `2e4a9ff353de7a137c49fff0c99bea1765a357a2`; exact-head review of `b535011` and [CI 40086438932](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40086438932) passed. The rest of this cell is the original delivery note: [READINESS](execution-plans/hybrid-search/READINESS.md) records the fresh dependency audits, merged #10/#12/#11 prerequisites, unmerged mobile foundation, eight pending operator decisions and the task readiness/blocker matrix. Exact-head review and CI are pending; the implementer has not accepted or merged. |
| T01-T29 implementation | T01-T27 merged (T18 Phase B real 1k run `7fec65a`, 2026-11-10; T19b `43f5db9`, 2026-11-11; T20-T23 merged; T24-T27 merged); T28 merged (T28a; 10k deferred); T29 merged (T29a, T29b) | [Task tracker](execution-plans/hybrid-search/TRACKER.md) is authoritative for per-task status, full reviewed SHA/review/CI evidence and merged SHA. Only review acceptance checks a task done; dependents require merge into main. |

Main baseline was 2237c7e5241a698258a28952150194b943d616b0. Search PR #10 and the local discovery mobile foundation were not merged during authoring. Fresh dependency policy evaluation on 2026-10-24 blocked main's mobile lock on zod 3.25.76 / GHSA-mrhx-c7xc-m3w5; the earlier braces/sprintf advisories were withdrawn, not patched here. The first handbook CI run additionally blocked the unchanged Python lock on six advisories across certifi, filelock, opentelemetry-api and setuptools; backend/mobile quality and secrets passed at that earlier head. See the dated evidence in REQUEST.md; later-head checks remain required. The handbook preserves current gates and requires rechecking prerequisite/security state. No unrelated workspace changes are included.

### Delivery update - 2026-10-24

[PR #10](https://github.com/SumukhaK/open-source-projectFinder/pull/10) was retained because it adds backend search controls/validation and contract tests absent from the documentation-only PR #11. It merged as 1e681ae5fe1bb309e793c225aa0513335d95ba15 after independent review of 3b80dad4fefb6ee5e8008ffbbe9217b22b501e2e and passing [CI 40083939979](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40083939979). A fresh 94-test run with the patched dependency environment passed, at 97.0% combined and 93.0% branch coverage. Both #12 and #10 used the reviewed-merge workflow with exact-head markers and passing current checks; no restrictions were bypassed.

The October 13 security/delivery paragraphs above are historical and superseded by this update: the braces/sprintf advisories were withdrawn, and the current Python/Zod blockers were fixed in #12 with no new exceptions. The prior node-forge tooling exception still expires on 2026-11-01. PR #11 now includes the actual delivered prerequisite code from main and updated readiness notes; its own exact-head review/checks and merge status remain authoritative in GitHub. T00-T27 are merged into main; T28 is in progress, T29a is merged (operator handbook and docs consistency) and T29b follows T28; the mobile discovery foundation, T24 and T25 are merged and T22/T26 are merged.

### T00 readiness delivery - 2026-10-24

[T00 PR #13](https://github.com/SumukhaK/open-source-projectFinder/pull/13) is a documentation-only readiness slice on base `2e4a9ff353de7a137c49fff0c99bea1765a357a2`. It records the current legacy keyword-search contract, the merged #10/#12/#11 prerequisites, and the still-unmerged mobile discovery foundation (no origin branch or PR; the local uncommitted WIP was not copied). Fresh audits: the Python lock has 59 dependencies and 0 known vulnerabilities; the npm lock has 4 high audit entries with one direct `node-forge 1.4.0` advisory `GHSA-86w9-cpqp-85rv`, covered only by the existing exception expiring 2026-11-01. Local checks: 94 backend tests passed, 97.0% combined / 93.0% branches, ruff/format/Bandit clean, 302 relative links/anchors resolved, and diff/secret checks clean. All eight policy decisions remain pending operator approval with blocking task IDs in [READINESS](execution-plans/hybrid-search/READINESS.md). No runtime, ingestion, scheduler, credential, gate or mobile change was made. At the time of that note T00 was not yet accepted; it has since been accepted and merged as `6dc4233` (see the hybrid [TRACKER](execution-plans/hybrid-search/TRACKER.md) change log). T01 is now prerequisite-ready.

## Documentation drift and discovery hardening - 2026-10-24

User request (verbatim):

```text
cut a branch from main and work on fixing issues to watch 2,3,4. im aware od first issue, we will deal with it later. also PR#13 is merged, so update ur graph and knowldge accoringly
```

Scope: the architect review's issues 2-4. Issue 1 (node-forge exception expiring 2026-11-01) is deliberately deferred by the user. Branch `claude/optimistic-franklin-06iy1f`, recut from main `6dc4233`.

| Feature | Status | Verification |
| --- | --- | --- |
| 2. Documentation drift | Complete (merged in PR #14) | backend README no longer calls search planned; invalid Latin-1 byte in README replaced with UTF-8 `·`; PR #11 and T00/PR #13 merges recorded here and in the hybrid TRACKER/READINESS with review/CI evidence; stale phase table and workflow checkboxes updated with evidence |
| 3. Unmerged mobile path in the plan | Complete (merged in PR #14) | ARCHITECTURE/README of the handbook now label `mobile/src/features/discovery/...` as a local uncommitted workspace file and point at prerequisite P2; T24-T26 remain blocked. The mobile foundation itself cannot be delivered from this checkout because it exists only on the operator's machine. |
| 4a. Non-ASCII ideas | Complete (merged in PR #14) | Keywords keep letters, digits and combining marks of any script. RED: Devanagari and CJK ideas returned 422 and `CafÃ©` became `caf`; GREEN after the change. Existing ASCII normalization tests unchanged. |
| 4b. Per-user GitHub quota | Complete (merged in PR #14) (mitigation) | Using each user's own token is kept by design. Rate-limited discovery reads now return 503 with `Retry-After` (GitHub's Retry-After/reset, or 60 s when GitHub gives no timing headers). RED: header missing; GREEN after the change. |
| 4c. Private `request._body` | Complete (merged in PR #14) | Replaced by a public-ASGI `BodyLimit` middleware that buffers up to `max_auth_body`, returns 413 and replays the body; it runs inside `protection`, so throttling still comes first. Chunked-body and direct ASGI tests cover delivery, oversize, disconnect and replay; real uvicorn smoke test returned 200 for a chunked login start and 413 for a 5,000-byte chunked body. |
| 4d. Per-request SQLite pruning / single host | Not changed | Already documented as single-host; a shared PostgreSQL/Redis limiter belongs to the deployment phase. Rewriting the pruning without a measured problem would be speculative. |

Verification (Linux, Python 3.13 scratch venv from `backend/requirements.lock.txt`; CI uses 3.11): `ruff check`/`ruff format --check backend scripts` clean; `python -m pytest backend/tests scripts/tests --cov=backend/app --cov-branch` 104 passed (was 94); `scripts/quality.py coverage` 97.2% combined / 93.5% branches; Bandit clean. Mobile code is unchanged and its suite was not run locally; PR CI runs mobile and E2E checks. No dependency, gate or exception change.

Delivery: [PR #14](https://github.com/SumukhaK/open-source-projectFinder/pull/14) passed exact-head review of `df6db41` and [CI 40088092750](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40088092750), and merged through the reviewed-merge workflow as `3fe8016` on 2026-10-24.


## T01 Milvus feasibility continuation - 2026-10-24

User request (verbatim): "awesome, please proceed"

Resume only T01 from the supplied DeepSeek handoff. The existing clean branch was fast-forwarded from 6dc4233 to current main 3fe801661d63e0b147f611f39f35f2f07a79e184 before changes, preserving the newer search fixes and T00 review record. Original checkout/mobile WIP is untouched.

Initial implementation plan (historical; now awaiting review): write failing behavior tests, then a bounded synthetic 1k-vector probe and private authenticated CPU/GPU Compose profiles. Verify official version/config sources, real operations and resource use independently for CPU/GPU; document SQLite/memory/runtime limits honestly. Run relevant checks/audits, update tracker to Awaiting review, open one PR and stop. Do not start T02, merge, approve policy decisions or change host memory/driver settings. Live tests depend on safe available resources; missing evidence remains blocked.

Verification/handoff: **Awaiting review, not accepted**. Real Milvus 2.6.26 / PyMilvus 2.6.17 CPU proof passed twice on 1,000 synthetic normalized vectors with HNSW/IP, scalar filtering, upsert/delete and owned-collection cleanup. Default/missing REST credentials are rejected. The real GPU 1k proof now also passes twice on operator-installed 617.42 with GPU_CAGRA/IP, clearing the earlier 551.61 startup failure. Host/archive and rebuild capacity remain untested; WSL SQLite 3.46.1 fails the WAL gate for T03, not T01 review. No CPU-only approval is inferred. See [T01 evidence](execution-plans/hybrid-search/T01_EVIDENCE.md) and [runbook](infra/milvus/README.md).

Implementation checks (2026-10-25, before this docs sync): 138 backend/policy/probe tests pass (96.8% combined coverage / 92.4% branches); Ruff/format/Bandit/pip-check pass; 69 locked Python dependencies audit clean, npm passes the unchanged policy with the existing node-forge exception only. Static validation covers 44 Markdown files and 335 links/anchors, diagram XML, conflict/fence checks and unchecked T01 acceptance. New behavior regressions were observed failing before their fixes. No local mobile rerun solely for this probe; required remote CI remains authoritative. The probe now requires Finished/all 1,000 rows indexed/zero pending rows after review exposed the default small-segment flat-scan risk; two corrected live CPU runs passed. Test containers were stopped without deleting volumes and the task-started Docker Desktop was stopped to release RAM; pre-existing WSL settings and unrelated applications/workspace files remain unchanged. [PR #15](https://github.com/SumukhaK/open-source-projectFinder/pull/15) is open and awaiting review; no T02 work or merge. The user explicitly instructed that the PR remain unmerged.


T01 documentation sync — 2026-10-25: update only the seven requested Markdown files with the existing [GPU execution results](https://github.com/SumukhaK/open-source-projectFinder/pull/15#issuecomment-6396209833), preserving the tested code at `20d7a84`. Plan/verification: check archived JSON/CSV hashes and exact measured values, clarify CPU/GPU timing limits and the separate T03 WAL prerequisite, run 138 tests/Ruff/format/link/diff/staged-secret checks, push one documentation commit, await new-head Quality pipeline and only then mark the PR ready for review. No code/tests/Compose/limits/dependencies/CI/security or host changes. Acceptance stays unchecked; no merge, approval marker or T02 work. The live PR head and full new SHA/CI link are maintained in the PR description because a commit cannot embed its own hash.

Documentation-sync verification (2026-10-25): `python -m pytest backend/tests scripts/tests -q` passed 138 tests; `ruff check backend scripts` and `ruff format --check backend scripts` passed. Local link/fence/diagram and diff checks pass. Staged-secret/private-value inspection passed; exactly seven Markdown files are staged, with no raw evidence or environment files. New-head CI remains required before ready-for-review delivery; live GPU measurements above are from the unchanged tested code, not a new hardware run.

## T02 CPU embedding adapter - 2026-10-25

User request (verbatim): "PR merged. well done. now Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T02, and execute only that task. Read all referenced documents, follow its instructions, raise a PR, then stop and wait for review."

Resume only T02 in a separate worktree at `E:\OpenSourceProjectFinder-t02`, cut from `origin/main` `7f94e2f5c8b0e68905dba367c584b4f74d98c175` (T01 merged via PR #15). The original checkout and mobile work were untouched. Plan: pin the model revision and safe-weight hashes; add a CPU-only adapter with injectable loading, explicit 512-token enforcement after prefixing, normalized 384-dimensional output validation and bounded batches; write behavioral RED tests with a deterministic fake encoder; implement the minimum GREEN; run a real local CPU smoke/benchmark; audit the optional dependency tree; update docs/tracker; open one PR and stop.

Verification/handoff: **Awaiting review, not accepted.** The adapter is `backend/app/services/embeddings.py`; the immutable manifest is `backend/app/services/embedding_model.json` for `intfloat/multilingual-e5-small` revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, 384 dimensions, 512 tokens, MIT, `model.safetensors` SHA-256 `1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477`, `tokenizer.json` SHA-256 `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39`. Query/passage prefixes are `query: ` and `passage: `; inputs that already carry a prefix are rejected. The optional CPU lock is `backend/requirements.embeddings.lock.txt` (42 packages, `torch==2.14.1+cpu`); the main CI lock is unchanged. Real Windows CPU smoke passed with verified cached hashes: 3 query and 12 passage vectors, all 384-dimensional and norm 1.0; warm-cache load 5.013 s; about 99.7 query vectors/s and 171.4 passage vectors/s; peak RSS 1224.1 MB. Focused RED was 16 failed/3 passed; GREEN is 22 focused and 160 total tests, 97.8% combined coverage / 95.5% branches. Ruff/format/Bandit/pip-check and both dependency audits (69 main + 42 embedding packages, 0 known findings) passed. [T02 evidence](execution-plans/hybrid-search/T02_EVIDENCE.md) and the [tracker](execution-plans/hybrid-search/TRACKER.md) are authoritative for the live PR/head; PR [#16](https://github.com/SumukhaK/open-source-projectFinder/pull/16) carries the exact head.

Initial implementation limits: the first real evidence was a small Windows warm-cache sample. Linux execution is now measured in the follow-up below; relevance quality, sustained concurrency and archive capacity remain untested. Unit tests use a fake encoder and never download a model. The adapter rejects over-budget input rather than truncating and does not claim a 1,000-character idea always fits 512 tokens. The API does not import the adapter yet; no query/embedding persistence, paid API, GPU model load or generic provider framework is included. The optional stack is not installed by the main CI lock, so a separate operator environment is required. No self-acceptance, merge or T03 work.


### T02 review follow-up recovery — 2026-10-25

Resume the interrupted follow-up on PR #16 from reviewed head86457ec, retaining OpenCode's seven matching uncommitted files. Scope: enforce cached snapshot/safetensors and both manifest hashes on the real CPU load path; explicit setup only for downloads; distinguish UnsupportedInput from model faults; prove the unchanged CPU lock and real offline smoke on WSL; fail closed on audit-pin rewrite drift. No API wiring, Milvus/T01 edits, T03/T13 implementation, policy exception, approval marker or merge.

Recovery baseline:28 existing focused tests pass and Ruff is clean. Linux venv `/home/sumukha/t02-venv-linux` already contains all42 pinned embedding packages; cached weights/tokenizer exist but supporting model configuration is absent. Plan: add failing regressions for model-fault classification and bounded explicit setup, make minimum fixes, complete Linux setup/offline smoke, run full coverage/static/audits and review, then push the same branch and await new-head CI. Record inherited verification separately from newly observed RED/GREEN; T02 remains Awaiting review.

Follow-up verification:44 focused /182 total offline tests pass; embeddings.py100% line/branch coverage, total98.0% combined/95.7% branches. Newly observed behavioral RED was11+3+2 failures before the corresponding fixes. The unchanged42-package CPU lock installed in Ubuntu26.04.1 /Python3.14.4; final explicit setup and HF_HUB_OFFLINE=1 smoke exit0, both hashes verified. Warm-cache load2.837s, query86.96vectors/s, passage153.65vectors/s, peak RSS1015.4MiB on the synthetic sample. The initial Linux cache-filter failure was fixed with a regression. Ruff/format/Bandit and both audits pass; four audit-guard fixtures fail closed as required. [T02 evidence](execution-plans/hybrid-search/T02_EVIDENCE.md) records commands, historical versus recovered results and limitations. Push the same PR #16 branch and await exact-head CI/review; no merge, acceptance checkbox, review marker or next task.

## Tracker sync for T01 and T02 - 2026-10-25

User request (verbatim):

```text
update the tracker
```

Scope: documentation only. Record the completed reviews and merges of T01 and T02 and refresh status lines that still described them as awaiting review. No code, tests, configuration, dependencies or CI changed.

- **T01** ([PR #15](https://github.com/SumukhaK/open-source-projectFinder/pull/15)): exact-head review of `403ec8f5b0f60c9daa40e8df92c700d1dcc21abe` ([review 5642730753](https://github.com/SumukhaK/open-source-projectFinder/pull/15#pullrequestreview-5642730753)), [CI 40184328241](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40184328241) passed, merged as `7f94e2f` on 2026-10-25. The sections above that say "awaiting review" or "remain unmerged" are the historical delivery notes. Open: host/archive and rebuild capacity; a WAL-fixed worker SQLite (3.51.3+, or the fixed 3.50.7/3.44.6 branches) before T03 uses WAL; the WSL runtime read `3.46.1 False`.
- **T02** ([PR #16](https://github.com/SumukhaK/open-source-projectFinder/pull/16)): first review of `86457ec` raised four non-blocking notes, all fixed on the same PR; final exact-head review of `c1a5b5ea540ba794fa025c2602393b2641207424` ([review 5643007484](https://github.com/SumukhaK/open-source-projectFinder/pull/16#pullrequestreview-5643007484)), [CI 40189393293](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40189393293) passed, merged as `e400076` on 2026-10-25. Open: API wiring and UnsupportedInput mapping (T13), relevance and capacity.
- Unchanged blockers: policy decisions D1-D8 and prerequisites P1-P3 in [READINESS](execution-plans/hybrid-search/READINESS.md); the node-forge 1.4.0 dependency exception expires 2026-11-01.


## T03 isolated archive catalogue - 2026-10-25

User request (verbatim):

```text
now Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T03, and execute only that task. Read all referenced documents, follow its instructions, raise a PR, then stop and wait for review.

Start from the latest origin/main (at or after 487cc52, which records T01/T02 as merged).

Runtime for real WAL evidence: WSL venv /home/sumukha/reporadar-worker-venv
(Python 3.11.17, SQLite 3.53.1, wal_is_fixed True, verified 2026-10-25).
Run the T03 catalogue tests and the WAL-enable path with that interpreter in WSL,
and record its sqlite3.sqlite_version in the T03 evidence. Keep the code check that
refuses WAL on an unpatched runtime (e.g. system 3.46.1) and test that refusal.
Do not modify the system Python/SQLite or this venv's interpreter.

A version gate already exists as scripts/milvus_probe.py::wal_is_fixed. Do not keep two
copies: if the catalogue needs it in backend/app, move it there with its tests and make the
probe import it, keeping the probe's behaviour and tests unchanged.

WSL needs about 6-7 GB of free RAM to start; if it fails with HCS_E_NO_SYSTEM_RESOURCES,
stop and tell me rather than changing .wslconfig or closing my applications.

If CI fails only because the node-forge exception expired (after 2026-11-01), report it;
do not edit the exception or weaken any gate.
```

Base: `487cc52c54c6b03e553f183a1e5764fd50c77899`; branch `codex/hybrid-t03-catalogue`. T00/T01/T02 are merged. Scope is synthetic/offline catalogue work; no pending corpus/retention/scheduling policy is activated.

| Slice | Status | Acceptance / verification |
| --- | --- | --- |
| Shared runtime gate and bounded central settings | Awaiting review | One WAL gate, refusal before DB creation, separate auth/archive paths |
| Catalogue v1 migration and transactions | Awaiting review | Repeat migrations/reopen preserve IDs, constraints reject invalid relationships, rollback is atomic |
| WSL evidence and handoff | Awaiting review | Real WAL reader/writer/checkpoint on SQLite 3.53.1; regressions, coverage, lint/security, PR awaiting review |

Non-goals: no ingestion, raw-file writer, vector publication, durable jobs, API/mobile changes or system/runtime modifications. Architecture flow is unchanged; existing planned diagrams remain accurate.

Verification: 222 tests pass in WSL Python 3.11.17 / SQLite 3.53.1; 97.8% combined / 95.3% branch coverage passes unchanged gates; Ruff lint/format and Bandit pass. Real catalogue WAL snapshots, commits, truncate checkpoint, reopen and integrity pass; system SQLite 3.46.1 fails the shared gate. Detailed RED/GREEN commands and rollback are in [T03 evidence](execution-plans/hybrid-search/T03_EVIDENCE.md). PR/current-head CI and independent trusted acceptance remain GitHub evidence; task is not accepted or merged.

T03 handoff: [PR #18](https://github.com/SumukhaK/open-source-projectFinder/pull/18), Awaiting review. Independent trusted acceptance and required current-head CI remain pending; no merge or next-task execution.


### T03 CI runtime review follow-up - 2026-10-25

User request (verbatim):

```text
Address the "Changes requested" review on PR #18 (T03, branch codex/hybrid-t03-catalogue,
reviewed head 46ff60f). Work on the SAME branch and PR; do not start T04.

Blocking fix: CI Backend quality fails (run 40195929309: 5 failed, 23 errors) because
actions/setup-python's Python 3.11.17 links an unpatched SQLite, so ArchiveStore correctly
refuses it. Make CI run the backend job on a WAL-fixed runtime, like the worker venv:
- In .github/workflows/quality.yml backend job, provision a pinned CPython 3.11
  python-build-standalone interpreter (e.g. via a pinned uv release with checksum
  verification, or an action pinned by full commit SHA) whose sqlite3.sqlite_version
  passes app.core.sqlite_runtime.wal_is_fixed. Install backend/requirements.lock.txt into
  it and run the existing ruff/pytest/coverage/quality.py/Bandit steps with it.
- Add a step that prints Python + sqlite3.sqlite_version and exits 1 unless
  wal_is_fixed(...) is True.
- Keep job permissions read-only, timeouts, caching and the quality gate unchanged.
  Do not weaken any gate, add exceptions or change dependency pins.
- Do NOT skip/xfail archive tests on unpatched runtimes and do NOT monkeypatch
  sqlite3.sqlite_version in the shared catalogue fixture. Keep the existing refusal tests.
Non-blocking (include if small): add pytest.mark.skipif(os.name != "posix") to the archive
store tests with a clear reason (platform restriction only; CI is Linux); note in
backend/README.md that the catalogue must live on a Linux-native path, not /mnt/c or /mnt/e.
Future schema changes go in migration 2+, never by editing migration 1.

Verify: reproduce the CI failure first (run the suite under a Python with SQLite < 3.51.3,
e.g. the system /usr/bin/python3 in a throwaway venv, expect the same RuntimeErrors), then
show the new CI-equivalent runtime passing: full pytest with coverage gate, ruff, Bandit.
Update T03_EVIDENCE.md with the CI interpreter/SQLite version and the new CI run link.
Push to the same PR, wait for CI, report the new head SHA and run link, then STOP for review.
NEVER merge, approve, write a review marker, or start another task.
```

Plan on the same branch/PR: (1) reproduce the 28 WAL refusals with the unchanged suite on an isolated system-SQLite venv; (2) pin the worker-family CPython archive by release, version and SHA-256 in the backend job, keeping the existing pip cache and checks, and add an explicit shared WAL gate step; (3) run the workflow steps locally with that archive, update evidence/operator migration notes and await all required CI before review handoff. No catalogue schema or dependency changes. Status: In progress; baseline head `46ff60f2acece4c7aa4c45fb7918b41da6444784`.

Progress as of 2026-10-26: phases 1 and 2 verified. The unchanged suite on actual SQLite 3.46.1 reproduced 5 failures and 23 errors; all nine backend workflow commands then passed using the checksum-verified standalone CPython 3.11.17 / SQLite 3.53.1 (222 tests, 97.8% combined / 95.3% branch coverage, Ruff and Bandit). The POSIX-only marker skips 40 catalogue tests on native Windows while all 8 shared gate tests pass; Linux skips none. All existing workflow steps, permissions, timeouts, caching, dependency locks, schema and safety gates remain unchanged. Phase 3: local verification and documentation complete; [CI run 40260379712](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40260379712) passed all five jobs at implementation head `4b8bebec510a92dab57619dae44eb60610de2037`, confirming the same runtime and coverage in GitHub. This documentation-only follow-up still requires current-head CI. Status: Awaiting trusted review, not accepted or merged. See [T03 evidence](execution-plans/hybrid-search/T03_EVIDENCE.md#ci-runtime-review-follow-up---2026-10-2526).


## T04 requested review fixes - 2026-10-26

User request (verbatim):

```text
Address the "Changes requested" review on PR #19 (T04, branch codex/hybrid-t04-archive-http,
reviewed head 2593688). Work on the SAME branch/PR; do not start T05 or other tasks.
TDD: for each item write the failing test first, record RED, then fix (GREEN).

1. 5xx Retry-After: in ArchiveGitHubReader._get, a 5xx with a short retry_at must wait
   max(backoff, retry_at - now), capped by archive_github_retry_max_wait (longer waits keep
   raising ArchiveUnavailable with retry_at). Test: 503 + Retry-After: 4 then 200 -> recorded
   sleep >= 4.
2. Secondary rate limit: a 403 whose JSON "message" mentions a (secondary) rate limit and has
   no Retry-After/X-RateLimit headers must be ArchiveRateLimited with retry_at = now + 60s via
   the existing _wait_or_raise. Plain 403 stays ArchiveForbidden; non-JSON 403 bodies must not
   crash. Tests for all three.
3. Content-verified blob identity: after base64 decoding, require
   hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest() == blob_sha
   for inline README content and for fetch_blob. Mismatch -> ReadmeInvalid / BlobIdentityMismatch.
   Skip only for README encoding "none" (no content). Update fixtures to use real git blob SHAs;
   add tests: correct hash accepted, one changed byte rejected (both paths).
Optional: note in T04_EVIDENCE.md that decoded-byte limits are enforced per decoded chunk, so a
single compressed network chunk may transiently inflate before the cap (GitHub-only origin).

Verify on Linux with the CI runtime if possible (WSL venv /home/sumukha/reporadar-worker-venv),
else Windows + rely on CI: full pytest + coverage gate, ruff check/format, bandit, git diff --check.
Update T04_EVIDENCE.md (RED/GREEN for these fixes) and the PR description (new head, CI link).
Push to the same PR, wait for CI, report the new head SHA, then STOP for review.
NEVER merge, approve, write a review marker, change dependencies/CI gates, or start another task.
```

Scope: only `archive_github.py`, its tests, backend README, evidence and this tracker. Reuse `_backoff`, `_wait_or_raise` and bounded JSON parsing; preserve OAuth, cache/redirect/size behavior and all dependencies/gates. Worktree `E:/OpenSourceProjectFinder-t04`, branch `codex/hybrid-t04-archive-http`, reviewed base `2593688c4baf4e75e7c92a8c7551f94f9c20e3bb`. Existing focused baseline: 128 passed on Windows Python 3.11.9. WSL stopped with 1.74 GiB free RAM; use allowed Windows checks plus required Linux CI without closing apps or changing system settings.

Plan: (1) RED/GREEN short 5xx retry delay and cap; (2) RED/GREEN secondary-rate-limit classification with safe plain/non-JSON fallbacks; (3) RED/GREEN byte-verified blob identity on README/blob paths and realistic fixtures; (4) full regression, unchanged coverage/lint/security checks, evidence, same-PR push and exact-head CI. Status: In progress. No merge, acceptance marker or later task work.

Progress: phases 1-3 verified with separate RED/GREEN runs, including malformed 403 parser edges. Phase 4 local verification passed: 147 focused tests; 329 full-suite tests with 40 existing Windows POSIX skips; 94.0% combined / 91.2% branch coverage; Ruff check/format and Bandit clean. Backend README and [T04 evidence](execution-plans/hybrid-search/T04_EVIDENCE.md#requested-review-fixes---2026-10-26) record behavior and the per-decoded-chunk memory limit. Status: Awaiting exact-head Linux CI and trusted review on PR #19; no acceptance, approval or merge.

## T05 deterministic content preparation - 2026-10-26

User request (verbatim):

```text
PR merged. well done. now Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T05, and execute only that task. Read all referenced documents, follow its instructions, raise a PR, then stop and wait for review.
```

Base `origin/main`: `776bf654551fd0466386c6bc008df6ae606b0dcb`. Branch: `codex/hybrid-t05-chunking`. T02 / PR #16 (`e4000764c97b3648ec0b08fe42989ee8d2e56463`) is an ancestor of this base; T03 / PR #18 is now merged. T04 is not a T05 dependency. No pending policy decision is activated by synthetic/offline preparation.

| Phase | Status | Verification criteria |
| --- | --- | --- |
| Read boundaries and baseline | Verified | Existing Windows suite: 182 pass, 40 existing POSIX-only catalogue skips; no failures |
| Normalize bounded metadata and Markdown | In progress | Behavioral RED/GREEN for Unicode, code fences, HTML/images/navigation, malformed/binary/oversized/absent README and repeated sections |
| Bound chunks and stable versioned identity | Planned | Metadata overview + selected sections; real tokenizer counts including prefix/title/special tokens <=512, content <=400, <=8 chunks, explicit omissions, stable IDs and semantic changes without star-count churn |
| Review and handoff | Planned | Full suite/coverage, Ruff/Bandit, real pinned-tokenizer smoke, required CI, one PR; await trusted review |

Scope: new `archive_index.py`, central hard bounds in `config.py`, explicit direct declaration of the already-locked Markdown parser, tests and documentation. Existing embedding adapter/counting and manifest are reused; no new tokenizer loader, dependency upgrade, schema, file writer, API, worker or vector publication.

Rulings: use zero overlap (within the task's <=50 bound) to avoid repeated content; chunker version records this policy. Drop raw-HTML blocks/HTML-bearing paragraphs rather than render them; retain ordinary Markdown prose/code as inert text. Reject an oversized or binary README to a metadata-only document with an explicit status; bound parser input separately and record clipping. Metadata inputs have a strict byte/type budget; invalid metadata fails before parsing. Preparation uses the loaded T02 adapter's actual tokenizer counts, with fake counters only in unit tests and a separate real-tokenizer check. These choices trade some coverage for bounded local work and require relevance evaluation in T27, not additional T05 features.

T05 implementation verification: 53 preparation tests pass; final Windows full suite 235 passed / 40 existing POSIX catalogue skips. Coverage 92.4% combined / 89.2% branches passes unchanged gates (new module 100%); Ruff and Bandit pass. Real hash-verified E5 tokenizer smoke passes seven synthetic cases offline (all <=400 content / <=512 final tokens, <=8 chunks, repeat deterministic), re-run on 2026-10-26 with the same result. No WSL start due to 3 GiB available RAM; Linux tests remain required CI. Algorithm/metadata bounds and exact operator contract: [T05 evidence](execution-plans/hybrid-search/T05_EVIDENCE.md). Status: Awaiting review; fresh author-independent preflight and PR CI pending, no acceptance.

## T05 word-boundary review follow-up - 2026-10-26

User request (verbatim):

```text
Follow-up on PR #20 (T05, branch codex/hybrid-t05-chunking, reviewed head bdd021c). Same branch/PR.
TDD: failing test first, then fix.
In backend/app/services/archive_index.py, after _fit returns a piece that ends mid-word (next
char is not whitespace) and a whitespace boundary exists within the last 20% of the piece, cut at
that whitespace instead; otherwise keep the hard cut (CJK, long URLs/tokens). Re-check fits() on the
adjusted piece. Tests: a long English section never splits a word; a no-whitespace section still
chunks within budget. Keep CHUNKER_VERSION "sections-v1" (nothing has been ingested yet) and note
the boundary rule in T05_EVIDENCE.md. Run full pytest + coverage gate, ruff, bandit; push, wait for
CI, report the new head SHA, then STOP. Never merge, approve or write a review marker.
```

Scope: body chunk selection in `archive_index.py`, its existing tests, backend README, T05 evidence and this tracker. Keep title fitting, tokenizer/prefix budgets, normalization, hard-cut fallback, chunk cap, version, dependencies and gates unchanged. The only caller is the offline preparation entry point; there is no ingested data or migration. Work on existing branch/PR #20 from clean reviewed head `bdd021cb76973ec3bab49d77d09e9ef8899231e9`.

Plan: (1) record RED for English word preservation and adjusted-piece budget validation, with bounded hard-cut/20% boundary controls; (2) retreat to the nearest qualifying whitespace after `_fit`, retaining the existing `fits()` check; (3) full tests/coverage, Ruff, Bandit, offline pinned-tokenizer smoke if available, documentation and exact-head CI on the same PR. Status: In progress; no acceptance, review marker, merge or later task. WSL is stopped with 4.34 GiB available RAM, below the prior startup target; use Windows checks plus Linux CI without changing applications or machine settings.

Expanded user request (verbatim; supersedes the earlier sequence):

```text
Follow-up on PR #20 (T05, branch codex/hybrid-t05-chunking, reviewed head bdd021c). Work on the SAME
branch/PR; do not start T06 or any other task.

STEP 1: Bring in main (T04 merged as d2354e9).
- git fetch origin && git merge origin/main into codex/hybrid-t05-chunking with a MERGE COMMIT.
  No rebase, amend or force-push.
- Resolve conflicts by keeping both sides:
  * backend/app/core/config.py: keep ALL ARCHIVE_GITHUB_* settings/validators from T04 AND all T05
    README/parse/metadata/token/chunk constants. Don't change any value from either side.
  * PROJECT_TRACKER.md: keep both the T04 and T05 sections, in chronological order.
  * execution-plans/hybrid-search/TRACKER.md: keep the T03 row exactly as on this branch, and keep any
    T04 text from main.
  * backend/README.md: keep both the archive reader (T04) and chunking (T05) sections.
- Run the full suite right after the merge, before any other edit. Everything must pass, including
  the T04 tests.

STEP 2: Word-boundary fix (TDD: write the failing test first and record RED, then GREEN).
- In backend/app/services/archive_index.py, _fit may return a piece that ends mid-word (the next
  character is not whitespace). When that happens and a whitespace boundary exists within the last
  20% of the piece, cut at that whitespace instead. Otherwise keep the hard cut (CJK, long
  URLs/tokens). Re-check fits() on the adjusted piece. The next chunk must start after the skipped
  whitespace: no leading spaces, no lost or duplicated characters.
- Tests:
  (a) a long English section never splits a word across chunks;
  (b) a section with no whitespace still chunks within the 400/512 token budget;
  (c) re-joining all chunk texts reproduces the section's words in order.
- Keep CHUNKER_VERSION "sections-v1" (nothing has been ingested yet). Document the boundary rule in
  T05_EVIDENCE.md.

STEP 3: T04 tracker sync (docs only).
In execution-plans/hybrid-search/TRACKER.md, mark T04 Merged with:
  - review: https://github.com/SumukhaK/open-source-projectFinder/pull/19#pullrequestreview-5649001232
    (accepted on head 1ada43a36382baa7c790f0c829a810b5f4a0c590)
  - CI: https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40289498384
  - merge commit: d2354e9 (PR #19)
Match the format of the existing T01-T03 rows. Leave T05 un-accepted: it is still under review.

STEP 4: Verify, push, stop.
- Linux with the CI runtime if WSL has RAM (venv /home/sumukha/reporadar-worker-venv, Python 3.11.17 /
  SQLite 3.53.1). Otherwise use Windows and rely on Linux CI.
- Run: python -m pytest backend/tests scripts/tests with the unchanged coverage gate, ruff check,
  ruff format --check, bandit -r backend/app, git diff --check.
- Update T05_EVIDENCE.md (merge result plus RED/GREEN for the boundary fix) and the PR description
  (new head SHA, CI link, note that main d2354e9 is merged in).
- Push to the same PR, wait for CI to go green on the new head, report the new head SHA, then STOP.

NEVER: merge, approve, or write a review marker; change dependencies, lockfiles, workflows, CI gates or
security exceptions; touch the system Python/SQLite or the worker venv interpreter; start another task.
```

Revised phases: (1) merge latest main with both sides preserved and immediately run the full suite; (2) RED/GREEN the boundary fix; (3) sync only T04's completed review/merge evidence while keeping T03 unchanged and T05 unaccepted; (4) full verification, evidence, same-PR push and exact-head CI. Phase 1 verified: merge commit `e7579f3` has reviewed T05 and main `d2354e95b47d8cf4d2d668d09d937e26669c0ed1` as parents. Immediate combined suite: 382 passed, 40 existing Windows POSIX skips, 94.9% combined / 92.9% branch coverage. T04 tests pass unchanged; no application edit preceded this run. Phases 2-4 in progress.

Follow-up progress: phases 1-3 verified. The boundary tests recorded 3 expected failures before implementation; 105 preparation/embedding tests now pass. Final combined Windows suite: 390 passed with 40 existing POSIX skips; 94.9% combined / 93.0% branch coverage; Ruff, Bandit and offline pinned-tokenizer checks passed. T04 tracker sync records its accepted head, review, CI and merge; T03 remains unchanged and T05 unaccepted. Phase 4 local verification complete; same-PR push and exact-head CI pending. See [T05 follow-up evidence](execution-plans/hybrid-search/T05_EVIDENCE.md#main-merge-and-word-boundary-review-follow-up---2026-10-26).


## Tracker sync for T04 and T05 - 2026-10-26

User request (verbatim):

```text
merge and then update the tracker and project readme
```

Scope: documentation only. PR #20 was merged by the reviewed-merge workflow on its exact reviewed head before this sync. This records the T05 merge in the task tracker and refreshes README status lines that still described T04 as not started and T05 as awaiting review. T04's tracker row and history were already synced inside PR #20. No code, tests, configuration, dependencies or CI changed.

- **T04** ([PR #19](https://github.com/SumukhaK/open-source-projectFinder/pull/19)): exact-head acceptance of `1ada43a36382baa7c790f0c829a810b5f4a0c590` ([review 5649001232](https://github.com/SumukhaK/open-source-projectFinder/pull/19#pullrequestreview-5649001232)), [CI 40289498384](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40289498384) passed, merged as `d2354e9` on 2026-10-26. Open: worker wiring (T09/T18) and live GitHub calls.
- **T05** ([PR #20](https://github.com/SumukhaK/open-source-projectFinder/pull/20)): exact-head acceptance of `99c9c1711e8fa2decb1384871e144b7a3adc5e18` ([review 5652759721](https://github.com/SumukhaK/open-source-projectFinder/pull/20#pullrequestreview-5652759721)), [CI 40330742961](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40330742961) passed, merged as `adfd0f8` on 2026-10-26. Open: inline-HTML paragraphs are dropped whole (revisit in T27 relevance evaluation); `CHUNKER_VERSION` must be bumped for any later boundary change once content is ingested.
- Unchanged blockers: policy decisions D1-D8 and prerequisites P1-P3 in [READINESS](execution-plans/hybrid-search/READINESS.md); the node-forge 1.4.0 dependency exception expires 2026-11-01, after which every PR's dependency audit fails until it is resolved.


## Tracker sync for T06 - 2026-10-27

User request (verbatim):

```text
merge and update the docs
```

Scope: documentation only. PR #22 was merged by the reviewed-merge workflow on its exact reviewed head before this sync. This records the T06 merge in the task tracker and task file, corrects stale status lines in the T00, T04 and T05 task files, and changes the README, REQUIREMENTS, SCOPE and backend README status from awaiting review to merged. No code, tests, configuration, dependencies or CI changed.

- **T06** ([PR #22](https://github.com/SumukhaK/open-source-projectFinder/pull/22)): the first review of `b2ae30e` requested separating fetch observation from content identity and refusing raw bytes without a README; both were fixed on the same PR. Exact-head acceptance of `41e5548933a514f800b7964e1a6eb759cac44952` ([review 5662649788](https://github.com/SumukhaK/open-source-projectFinder/pull/22#pullrequestreview-5662649788)), [CI 40455506122](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40455506122) passed, merged as `c73c457` on 2026-10-27. The catalogue is now at schema v2.
- Open: `archive_repositories.full_name`/`metadata_json` keep first-seen values (T10/T19 own refreshing them); unreferenced content files left after a caller rollback are cleaned up by T08.
- Next unblocked: T07 (Milvus adapter) and T16 (discovery planning); T08 needs T07. Unchanged blockers: D1-D8 and P1-P3 in [READINESS](execution-plans/hybrid-search/READINESS.md); the node-forge 1.4.0 dependency exception expires 2026-11-01.


## T16 partitioned rolling-year discovery - 2026-10-27

User request (verbatim; an OpenCode/DeepSeek handoff for the work it could not finish):

```text
Objective

* Implement only T16 ("Plan partitioned rolling-year discovery") from `execution-plans/hybrid-search/TRACKER.md`, raise one PR against `main`, then stop and wait for review.
...
Focused GREEN: 20 passed. Now the full verification gates.

deepseek ran out of session limit at this stage, can u verify this work and take it further ?
```

Follow-up request (verbatim):

```text
if I finish the work, I'm partly an author of it, so my review of it wouldn't be fully independent. thats ok i trust u enough to handover it. finish the work, review it and merge if its acceptable then update the tracker and the docs
```

Scope: one production module (`backend/app/services/archive_partitions.py`) plus tests and docs. It is a pure planner: no HTTP, persistence, worker, scheduler, dependency, config or CI change. The owner pushed DeepSeek's uncommitted planner as `8eaaa1b`. Claude Code verified it and found that, from the root, only pushed-time splits were reachable within depth 8, and that partition trees and selection caps were not serializable. Claude Code fixed both test-first (RED 6 failed, then GREEN) in `e52d5fe`.

Status: Merged via PR #24 as `539d02e` (2026-10-27) after exact-head review of `e821192` and [CI 40458476274](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40458476274); [T16 evidence](execution-plans/hybrid-search/T16_EVIDENCE.md). Verification: 524 passed on CPython 3.11.17 / SQLite 3.53.1; module 100%; 97.6% / 96.3% coverage; Ruff and Bandit clean. Review is by a partial author, at the owner's explicit direction.

Tracker sync: the T16 tracker row, history, task file, evidence status and README were updated in a separate documentation PR after the merge. Next unblocked tasks are T07 (Milvus adapter); T08 needs T07, and T17 needs T08 and T16. The node-forge 1.4.0 dependency exception expires 2026-11-01.


## T16 live-search follow-up recorded - 2026-10-27

User request (verbatim):

```text
Not yet tested against real GitHub search: that needs the dedicated worker token (P1). The first real run in T18 should log the result counts for each partition. please update this in the tracker adn remind me once we are cloe to finishing these tasks
```

Scope: documentation only. The open follow-up is recorded under "Blockers and decisions" in the [task tracker](execution-plans/hybrid-search/TRACKER.md) and as an acceptance requirement in [T18](execution-plans/hybrid-search/tasks/T18-backfill.md): the first approved real run must log per-partition query, reported count, incomplete flag, pages, IDs and split/unresolved decision, and confirm qualifier behaviour. The reviewer will remind the owner when T17 nears merge and before T18 starts; P1 (worker credential) must be provided first.


## node-forge bump plan - 2026-10-27

User requests (verbatim):

```text
node-forge exception: expires on 1 Nov, five days from now. how are other developer cooping with this, there has to be a work around, no ?
```

```text
Want me to prepare that PR now and merge it on the 29th? plan this bumping strategy and add it in tracker and make sure it gets looked at on 29th
```

```text
oe ifu can raise a PR and add a github action to trigger u to look at it on 29th thats good too
```

Plan:
- **The release:** node-forge 1.4.1 was published on 2026-10-27 by the existing maintainers. Its changelog fixes CVE-2026-85393, which is the advisory behind GHSA-86w9-cpqp-85rv, plus four further high-severity advisories that affect ≤1.4.0.
- **No Expo change:** both dependents already accept `^1.3.3`, so no Expo change and no override is needed.
- **Changes in the PR:**
  - the lockfile entry only (version, resolved URL and integrity; the tarball's SHA-512 was checked against the registry);
  - the now-unneeded exception is removed, because `scripts/quality.py` fails on any expired exception entry, even without a matching finding;
  - the current-state docs are updated.
- **Local check:** `npm audit --package-lock-only` reports 0 vulnerabilities.
- **On 2026-10-29:** a scheduled session check-in re-verifies the release (still latest, not deprecated), the integrity, the audit and CI, then merges via the reviewed-merge workflow. That leaves a two-day soak and two days of margin before the 2026-11-01 expiry.
- **Fallback:** if 1.4.1 is pulled, a new exact, short-lived exception.
- **Why no GitHub Action:** a workflow cannot wake this Claude session, so the check-in is a scheduled task on the session instead.


## T07: minimal Milvus collection adapter (2026-10-27, awaiting review)

Request, verbatim:

> PR merged. well done. now Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T07, and execute only that task. Read all referenced documents, follow its instructions, raise a PR, then stop and wait for review.

Base: `c821ce1e93c144482c6aaf934e7db6d88306464c`, latest fetched main. Branch: `codex/hybrid-t07-milvus-adapter`. T01/PR #15 (`7f94e2f`), T02/PR #16 (`e400076`) and T03/PR #18 (`776bf65`) are merged prerequisites. T06 is not a prerequisite and is not included. Pending corpus/retention/visibility decisions do not block synthetic adapter verification.

Plan and acceptance:

1. Read current manifest, catalogue/chunk identities, pinned SDK/server contracts and baseline tests. Baseline Windows suite: 390 passed, 40 platform skips; Docker/WSL stopped and 2.79 GiB RAM available, so real-server checks await headroom.
2. TDD: central settings and bounded vector/filter records; collection schema/generation/profile checks; idempotent bounded upsert, readiness, search and ID-only deletion. Reject mismatched model/dimension/metric, malformed filters, partial writes and stale aliases. Keep raw content in the catalogue, disable dynamic fields, use normalized IP and explicit CPU/GPU selection.
3. Verify against a real selected GPU server using synthetic data only, including filter/update/delete and maximum supported top-K. Record unavailable evidence honestly; preserve host settings and existing data. No ingestion, SQL publication, alias switching, API wiring or scheduler.
4. Full tests/coverage, Ruff/format, Bandit, whitespace and secret inspection; update evidence/docs; inspect diff, push one PR, wait for required CI and independent review. Do not accept or merge.

Progress: implementation, TDD and real GPU 1k verification complete; [evidence](execution-plans/hybrid-search/T07_EVIDENCE.md). Windows 464 passed (41 platform/integration skips), WSL 504 passed (only opt-in integration skipped), with 98.4% combined / 97.3% branch coverage on the unchanged Linux gate. Ruff/format/Bandit passed. Two implementation-review findings were fixed through RED/GREEN. Required PR CI and independent trusted acceptance remain pending; no merge. The code index covers an older checkout and misses the archive modules; current source reads were used instead.

Main advanced through T06 and T16 while T07 was running. Merged main `e9b95ded3455dec7ee61df74c1fae2cb5300c0e2` into the same branch, preserving both tasks' code/settings/docs and all tracker history. The full WSL suite after conflict resolution passed: **598 tests**, one opt-in server skip, **97.5% combined / 96.2% branch coverage**, Ruff/format/Bandit pass. [PR #28](https://github.com/SumukhaK/open-source-projectFinder/pull/28) remains T07 only relative to main.


## Tracker sync for T07 - 2026-10-27

User request (verbatim):

```text
merge, update tracker and hsow me what is the overall status so far
```

Scope: documentation only, on a separate docs branch the owner approved (`claude/docs-t07-sync`), because the reviewer's usual branch holds the node-forge bump PR #27 (planned merge 2026-10-29). PR #28 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T07** ([PR #28](https://github.com/SumukhaK/open-source-projectFinder/pull/28)): the first review of `c721b8d` found sound code but a merge conflict with main and no required CI. Main was merged in, and the exact-head acceptance of `265d34201f679d21059450a71d7c031b7f28944d` ([review 5665285392](https://github.com/SumukhaK/open-source-projectFinder/pull/28#pullrequestreview-5665285392)) followed, with [CI 40484923241](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40484923241) passing. Merged as `21e6db3` on 2026-10-27.
- Open: three optional nits (ordinal bound, manifest dimensions, `close()` guard); capacity, relevance and latency beyond the 1k synthetic proof; the serving alias and activation (T08/T13).
- Next unblocked: **T08** (publish revisions with crash-safe reconciliation; needs T06 + T07, both merged). T17 then needs T08 and T16.


## deepmerge audit exception - 2026-10-28

User request (verbatim):

```text
go ahead with the deepmerge exception in PR #27 then update the tracker
```

Scope: dependency policy and documentation only, added to the node-forge PR #27.

- **What failed:** GHSA-gcqx-w48m-w2h4 / CVE-2026-93753 is a low-severity prototype-poisoning advisory, published 2026-09-18, affecting deepmerge 4.2.0-4.3.1. It began failing the required dependency audit on main and on every PR; it was first seen on T08's PR #30.
- **No patch exists:** 4.3.1, from 2023, is the latest release.
- **Exposure:** deepmerge is reached only via `@expo/config` (build-time configuration) and `jest-config` (tests), both merging trusted local configuration. A full `npx expo export --platform all` (2026-10-28) produced iOS, Android and web bundles with no deepmerge code.
- **Why an exception:** `npm audit`'s only fix is an Expo/Jest major downgrade, which policy forbids. The owner approved an exact exception in `.ci/quality-policy.json`: npm / deepmerge / 4.3.1 / GHSA-gcqx-w48m-w2h4, expiring 2026-12-31, with a written reason.
- **Docs updated:** `docs/QUALITY_PIPELINE.md`, README, `mobile/README.md` and the hybrid-search tracker blockers.
- **Next:** PR #27 merges on 2026-10-29 at the scheduled check-in. T08 (PR #30) and other open PRs then merge main to get a green audit. Recheck for a deepmerge patch or replacement before 2026-12-31.

Update (2026-10-28): node-forge 1.4.2 was published the same day as 1.4.1 and fixes a 1.4.1 regression: `pem.decode()` threw a `TypeError` on Buffer input. The lock was moved to 1.4.2, with its integrity checked against the registry tarball, before merging. The merge was brought forward from 2026-10-29 because T08 (PR #30) was blocked only by the red audit; the owner forwarded the T08 implementer's request to merge PR #27.


## Tracker sync for T08 - 2026-10-28

User request (verbatim):

```text
merge and update the tracker
```

Scope: documentation only. PR #30 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T08** ([PR #30](https://github.com/SumukhaK/open-source-projectFinder/pull/30)):
  - The first review of `8c34ca0` found that a stale pending revision could be replayed over a newer active one; this was reproduced. It also asked for a read-side filter for vector hits.
  - Both were fixed in `4b0ff12`.
  - The required audit was red only on deepmerge until PR #27 merged (`0e6dcaa`); main was then merged in.
  - Exact-head acceptance of `679bdd3e8646ebc0501d64a539e3beaebdc9ecc4` ([review 5679689301](https://github.com/SumukhaK/open-source-projectFinder/pull/30#pullrequestreview-5679689301)), with [CI 40655620747](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40655620747) passing. Merged as `952f7e2` on 2026-10-28.
- **Next unblocked, in parallel:** T09 (one repository end to end), T10 (eligibility and public identity) and T17 (runs, checkpoints and fenced leases; T08 and T16 are both merged).
  - T09's real content acquisition still needs D2 (licence policy).
  - Remind the owner about the T16 live-search follow-up (P1 worker token, per-partition logging in T18) when T17 nears merge.
- **Expiring:** the deepmerge exception expires 2026-12-31.
# T10 — source eligibility and public identity (2026-10-28)

Status: Awaiting review. Branch `codex/hybrid-t10-visibility`, base main
`d1ae76139ba80dd3eac5d3b5dc1656a41387eb35`. T04 (`d2354e9`) and T08
(`952f7e2`) are ancestors of this base. D4 remains pending; production serving
is not enabled by this task.

Original task request, verbatim:

```text
Implement exactly T10 ("Validate source-specific eligibility and public identity") from
execution-plans/hybrid-search/TRACKER.md.

Read AGENTS.md, execution-plans/hybrid-search/README.md, REQUEST.md, ARCHITECTURE.md (per-source eligibility,
visibility/validation cache, ambiguous-404 rules), EXECUTION_GUIDE.md, REVIEW_CHECKLIST.md, READINESS.md (D4
is pending) and tasks/T10-visibility.md. Read the current backend/app/discovery.py (live GitHub search and
details), integrations/github.py, integrations/archive_github.py (T04), services/archive_publication.py (T08:
load_active_chunks, filter_active_hits), core/archive_store.py and core/config.py.

Branch: fetch origin/main, create codex/hybrid-t10-visibility FROM origin/main, record the base SHA.
Prerequisites T04 and T08 are merged.

Scope (about 1-5 production files): a small module such as backend/app/services/eligibility.py, plus settings,
tests and docs. Do not wire it into the API (that is T13/T15).
1. Archive eligibility: the hit belongs to the active, published, complete revision (reuse T08 helpers); the
   repository is not suppressed; pushed_at is within the rolling UTC 365-day cutoff, with the inclusive boundary
   and fixed per request.
2. Live eligibility: public, not archived, and the returned numeric ID matches. There is NO archive cutoff,
   licence or membership gate on live results, so a valid older live-only hit must survive.
3. ID-bound validation cache keyed by numeric repo ID, with a bounded TTL from a setting
   (ARCHIVE_VISIBILITY_TTL_SECONDS, default 900, capped; final value pending D4). A matching live hit in the
   same request supplies fresh metadata, so do not make a redundant validation call.
4. Archive-only candidates need a fresh (within-TTL) ID-bound check.
   - Private, archived or 404: suppress. Record a content-free suppression the archive cannot override.
   - Outage, 429 or 5xx: drop the candidate and return a structured incomplete status (fail closed).
   - Invalid credential (401): fail the archive branch with incomplete status. Never purge or suppress the
     catalogue because of it.
   - A rename or reuse of an old owner/name must not authorise another repository's content.
   If suppression needs persistence, use an additive migration 3 in archive_store.py, following the existing
   rule: never edit migration 1/2.
5. A suppressed or stale candidate must not be resurrected by stale vectors or stale cache entries.

TDD: write each failing test first, record RED, then GREEN. Cover: exactly-at and just-over the cutoff;
older-created but recently-pushed; rename and old-name reuse; archived, private and 404; stale and expired
validation; GitHub outage (incomplete, nothing suppressed); 401 (nothing purged); a valid older live-only hit
kept while invalid archive evidence cannot attach to it; no redundant check for a matching live hit.
Use fake HTTP only. No live GitHub calls are needed.

Verify on Linux with the CI runtime if possible (WSL venv /home/sumukha/reporadar-worker-venv), else Windows
plus Linux CI: pytest backend/tests scripts/tests with the unchanged coverage gate, ruff check/format, bandit,
git diff --check. Before requesting review, merge the latest origin/main (merge commit, keep both sides of any
conflict, remove no line from main) so required CI runs.

Update T10_EVIDENCE.md, the task file, backend README and the tracker row to Awaiting review. State that
production serving stays gated by D4. Raise ONE PR against main and report the PR URL, exact head SHA and
evidence. Then STOP AND WAIT FOR REVIEW.
NEVER: merge, approve, write a review marker, change dependencies, lockfiles, CI gates or
.ci/quality-policy.json, add a global archive post-filter on the combined list, use owner/name identity, fail
open on stale content, or start another task.
```

Implementation plan and acceptance criteria:

1. Add regression tests and a small eligibility service: keep live and archive
   outputs separate; require strict numeric identity/public/unarchived flags;
   reuse `filter_active_hits` and authoritative catalogue timestamps. Pin UTC
   cutoff once per call. Verify exact boundary, old creation, invalid revisions.
2. Add ID-keyed, bounded in-process validation caching (TTL 1–900 seconds,
   default 900, provisional pending D4). Prefer same-request live metadata;
   otherwise use T04's existing bounded reader without conditional responses.
   Names route the HTTP request only; numeric equality authorizes content.
3. Add migration 3 with a content-free, persistent suppression ledger independent
   of content rows. Suppression overrides cache/publication; no automatic unsuppress
   or purge. Map validation failures to sanitized structured incomplete reasons;
   a 401 invalidates the archive branch, preserving valid live hits.
4. Prove migration compatibility, cache expiry, rename/reuse and concurrent
   suppression/revision changes with real SQLite and fake HTTP. Run the full
   suite, coverage/lint/security, fresh branch review, merge latest main, then
   open one PR and wait for CI/review. Preserve all existing gates and decisions.

Only three production files are planned: eligibility service, central settings
and additive catalogue migration. API callers and T04/T08 behavior remain intact.
The final eligibility read transaction rechecks active revision and suppression
after network work. Request orchestration/deadlines, purge/revalidation and
production policy approval belong to later tasks.


## Tracker sync for T10 - 2026-10-28

User request (verbatim):

```text
merge and update the tracker
```

Scope: documentation only. PR #32 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T10** ([PR #32](https://github.com/SumukhaK/open-source-projectFinder/pull/32)): exact-head acceptance of `ab2582dcf44cefd897113faf0e51fb29dc0a4e6a` ([review 5684411842](https://github.com/SumukhaK/open-source-projectFinder/pull/32#pullrequestreview-5684411842)), with [CI 40705489977](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40705489977) passing. Merged as `22295fa` on 2026-10-28.
  - The catalogue is now at schema v3 (additive `archive_suppressions`).
  - Production serving is gated by D4.
- **Follow-ups recorded in the task tracker for T19/T20:**
  - refresh the catalogue's scalar metadata, including `pushed_at`;
  - add an explicit re-check path for sticky suppressions.
- **Next unblocked:** T11 (adapt GitHub candidates without breaking legacy search; T00 and T10 merged). T09 (pilot evidence waits on the P1 token and an approved pilot repository/licence) and T17 remain available.

## T09 completion plan — 2026-10-28

Continue the owner's T09 request: verify OpenCode's work, finish exactly the
single-repository operator command, run tests, open one PR and stop for review.
Original base: d1ae76139ba80dd3eac5d3b5dc1656a41387eb35. Existing uncommitted
OpenCode implementation preserved as 9bfed5a; latest main merged without rebase.

Review findings and plan:
1. Existing 177 worker/HTTP tests pass; historical OpenCode RED evidence is absent.
2. Add failing regressions for raw exception leakage, cleanup failure, licence
   refusal before README download, numeric-ID/rename consistency, bounded IDs,
   unchanged semantic replay after nonsemantic source changes, and incomplete
   active revision handling. Fix only the relevant worker/acquisition boundaries.
3. Reuse T02/T04/T05/T06/T07/T08. Keep migration 3 suppression intact; no automatic
   unsuppression. Keep scalar refresh and suppression recovery in T19/T20.
4. Verify full suite/coverage, lint/format, Bandit, current main integration and CI.
   WSL startup failed with ERROR_NO_SYSTEM_RESOURCES; use Windows plus Linux CI.
5. Real ingestion stays BLOCKED until owner approves a numeric repository ID and
   licence and configures a dedicated P1 token. No real fetch without approval.

Production scope: worker, central settings, numeric GitHub reader, and the shared preparation section bound (four files).
No dependency/lock/workflow/security-gate changes, scheduler, bulk crawler, API,
review marker, approval or merge. Acceptance requires real evidence or an explicit
BLOCKED record; tests cannot substitute for a real repository/model/Milvus run.

T09 verification update (2026-10-29): 701 passed / 49 skipped on Windows; coverage 94.2% combined / 92.1% branches; Ruff/Bandit/diff checks pass. Fresh review reproduced and fixed a token-versus-byte section limit mismatch (RED 1 failed, GREEN 103 worker/chunker tests). Awaiting review; real pilot remains BLOCKED. [Evidence](execution-plans/hybrid-search/T09_EVIDENCE.md).

### T09 owner execution prompt (verbatim)

```text
Implement exactly T09 ("Ingest one repository end to end") from execution-plans/hybrid-search/TRACKER.md.

Read AGENTS.md, execution-plans/hybrid-search/README.md, REQUEST.md, ARCHITECTURE.md, EXECUTION_GUIDE.md,
REVIEW_CHECKLIST.md, READINESS.md and tasks/T09-one-repository.md. Read the current code and tests you will
reuse: backend/app/integrations/archive_github.py (T04), services/archive_index.py (T05),
services/embeddings.py (T02), services/archive_content.py (T06), integrations/milvus.py (T07),
services/archive_publication.py (T08), core/archive_store.py, core/sqlite_runtime.py and core/config.py.

Branch: fetch origin/main, create codex/hybrid-t09-one-repository FROM origin/main, record the base SHA.
Prerequisites T04, T05 and T08 are merged.

Scope (about 1-5 production files): backend/app/workers/archive.py, an operator command such as
`python -m app.workers.archive ingest --repo-id <numeric id>`, plus settings, tests and docs.
1. Preflight, with an actionable sanitized error and a non-zero exit for each failure:
   - settings are valid;
   - the dedicated worker token is present (never print it);
   - the pinned E5 manifest and model load offline;
   - Milvus is reachable, the 2.6 server and the collection/index contract match, and the collection is loaded;
   - the archive catalogue opens under the WAL gate;
   - free disk is above a configured minimum.
2. Acquire with ArchiveGitHubReader by numeric repository ID only (never owner/name as identity).
3. Eligibility. Refuse, with a clear exit, when the repository:
   - is not public, is archived or is a fork;
   - has pushed_at older than the rolling UTC 365-day cutoff (inclusive boundary);
   - has a licence not in ARCHIVE_LICENSE_ALLOWLIST. This is a new setting with NO default; empty means refuse
     everything, because policy D2 is not approved yet.
   A missing README still publishes the metadata-only document from T05.
4. prepare_repository (T05), then persist_revision (T06).
5. If the repository's active published revision already equals this semantic_hash, make ZERO embedding calls
   and zero Milvus writes; report "unchanged".
6. Otherwise embed the passages with the T02 adapter, build T07 VectorChunks, then publish_revision (T08), then
   reconcile (T08).
7. Print a sanitized JSON summary: repo_id, revision, chunk counts, embed calls, vectors written, timings,
   result. Never print a token, README text or user data.

TDD: write each failing test first, record RED, then GREEN. Use fake HTTP/model/Milvus for unit tests:
invalid ID, private/archived/fork, licence not allowed, cutoff exactly-at and over, missing README, unchanged
replay (assert 0 embed calls), invalid model, unreachable or wrong server, interruption after vectors (the
prior active revision still serves; a replay completes without duplicate IDs).

Real evidence (required for acceptance; record it as BLOCKED if unavailable, never fake it): one owner-approved
public repository with an allowed licence, on the local Milvus profile. Show:
- the first run publishes;
- the second run reports unchanged with 0 embed calls;
- a T07 search returns its chunks through filter_active_hits.
Real ingestion needs the owner's P1 worker token and the owner's approval of that repository and licence. Ask
before any real fetch.

Verify on Linux with the CI runtime if possible (WSL venv /home/sumukha/reporadar-worker-venv), else Windows
plus Linux CI: pytest backend/tests scripts/tests with the unchanged coverage gate, ruff check/format, bandit,
git diff --check. Before requesting review, merge the latest origin/main (merge commit, no rebase or
force-push, keep both sides of any conflict, remove no line from main) so required CI runs.

Update T09_EVIDENCE.md, the task file, backend README and the tracker row to Awaiting review. Raise ONE PR
against main and report the PR URL, exact head SHA and evidence. Then STOP AND WAIT FOR REVIEW.
NEVER: merge, approve, write a review marker, change dependencies, lockfiles, CI gates or
.ci/quality-policy.json, bulk-crawl, add a scheduler or public ingestion API, or start another task.
```


### T09 approved pilot follow-up — 2026-10-29

Owner request (verbatim):

```text
Approved pilot for PR #34: https://github.com/fastapi/typer, repo ID 229937405, licence MIT.
This approval covers this one repository and licence only (narrow D1/D2); ingest nothing else.
The token is in E:\OpenSourceProjectFinder-t09\backend\.env as ARCHIVE_GITHUB_TOKEN, and
ARCHIVE_LICENSE_ALLOWLIST=["MIT"] is set there. Never print the token. If you run the worker inside
WSL instead, tell me the WSL backend path and I'll put the .env there. Continue with the run and
evidence steps.
```

Verification: actual application head `7da7f40` published 8 chunks, unchanged replay
made zero embedding calls/writes, and real T07 search retained all eight hits through
T08. WAL fixed SQLite 3.53.1; pinned offline E5; GPU-profile Milvus. Evidence in
[T09_EVIDENCE](execution-plans/hybrid-search/T09_EVIDENCE.md). Zero indexed rows mean
this is small functional proof, not measured GPU acceleration/capacity. Approval is
limited to this one MIT repository; broader policy and D4 remain pending. Services
stopped with data preserved. This documentation-only follow-up waits for CI and
review on PR #34; no approval, marker, merge or next-task work.

## Tracker sync for T09 - 2026-10-29

User request (verbatim):

```text
merge and update the tracker
```

Scope: documentation only. PR #34 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T09** ([PR #34](https://github.com/SumukhaK/open-source-projectFinder/pull/34)): exact-head acceptance of `722e62a8b02bd071e0e79eb42cf19dece54cfe61` ([review 5694484582](https://github.com/SumukhaK/open-source-projectFinder/pull/34#pullrequestreview-5694484582)), with [CI 40837980879](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40837980879) passing. Merged as `7766744` on 2026-10-29.
  - Live pilot on the owner-approved fastapi/typer (229937405, MIT) only: published 8 chunks; unchanged replay made 0 embedding calls and 0 writes; real search returned 8/8 active hits. Eight rows sit below Milvus's index threshold, so there is no GPU acceleration or capacity claim.
  - The approval is a narrow D1/D2 exception for that one repository. D2 (corpus licence policy) and D4 (production serving) remain pending.
  - P1 now exists privately on the owner's laptop; confirm its rotation/revocation ownership before T18/T19.
- **Next unblocked:** T11 (adapt GitHub candidates without breaking legacy search) and T17 remain available. T18 still needs the T16 live-search logging follow-up.

## Policy decisions D2 and D4 - 2026-10-29

Owner statements (verbatim):

```text
D2, which licences are allowed: a licence is the legal permission that comes with a project. MIT means "anyone can copy and reuse this." Other licences have stricter terms. Before the app collects thousands of projects, you need to decide which licences it may collect. simple, take only whats public. i dont want to get sued
```

```text
D4, when the library can be used in real search: the library can contain stale information, for example a project that was public last week and is private today. D4 is your rule for how that's handled before real users see results from it. good question, we shold have a periodic check for this, update new repos to our db, deleting stale and turned into private should be higher priority than deleting what goes out of"last 365 days" concept we have. at least thats my opinion, u tell me what is the right thing to do
```

```text
What protects you is the licence. Licences like MIT explicitly say "anyone may copy this, just keep the credit." If the library holds only projects with those licences and always links back to the original, you're doing exactly what the authors permitted. fair point, but we are merging github api search results with our db, so those "risky" projects can come as part of search api result, right ? so keep only completetly safe to keep data in our db
```

```text
D4: keeping the library honest. It needs three layers. sounds good, reflect in docs that we made these decesions and update them on remote repo
```

Recorded decisions (details in [TRACKER](execution-plans/hybrid-search/TRACKER.md#blockers-and-decisions), [READINESS](execution-plans/hybrid-search/READINESS.md#3-decision-gates)):

- **D2:** store only permissive-licence content (`MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `Unlicense`, `CC0-1.0`). No-licence, unknown and copyleft repositories are never stored, but can still appear as live GitHub results, which are not persisted. Archived results link back to the original. This is general guidance, not legal advice.
- **D4:** check every archive hit before serving (T10, ≤15 min cache, fail closed). A periodic sweep removes private/deleted repositories first, then disallowed licence changes, then refreshes and adds, with 365-day age-outs last. The operator can remove a repository on request.
- **Still pending:** D1 corpus cap, D3 retention, D5/D6 backups, D7 schedule, D8 quality thresholds.

## T11 keyword candidates - 2026-10-29

User request (verbatim):

```text
PR merged. well done. now Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T11, and execute only that task. Read all referenced documents, follow its instructions, raise a PR, then stop and wait for review.
```

Status: Awaiting review. Branch `codex/hybrid-t11-keyword-candidates`, base
`2492d60401ea698017bc1a3386da1b02ddf24dd5` (fetched `origin/main`). T00 and T10
are merged; T10 is `22295fa`. D1-D8 are recorded, and T11 does not depend on the
policy gates. Implementation and verification evidence:
[T11 evidence](execution-plans/hybrid-search/T11_EVIDENCE.md). PR:
[#38](https://github.com/SumukhaK/open-source-projectFinder/pull/38).

Scope (about 1-5 production files): reuse the merged legacy keyword adapter,
add a small internal GitHub candidate source that returns ranked live candidates
with completed/incomplete/unsupported/failed status, translate only typed
language/licence filters safely, and keep `POST /projects/search` behaviour
exactly as merged. Do not add the T12 fusion, T13 orchestration or T15 route.

Phases and verification:

1. Baseline: run the existing discovery/provider tests and record the exact
   command, platform, date and result. Confirm the current legacy response shape,
   default page size, keyword cap and provider failure mapping.
2. RED: add focused tests for the candidate source: ranked public/unarchived
   live candidates (including old and copyleft live hits), 100-candidate bound,
   completed-empty versus unsupported/incomplete, long/stop-word/Unicode/
   operator-like ideas, `incomplete_results`, provider limit/error, typed filter
   quoting/rejection, and unchanged legacy defaults. Run them and record expected
   assertion failures.
3. GREEN: extract the existing stop-word/Unicode/six-keyword/256-character
   compiler into a pure helper used by both the legacy route and the candidate
   source; implement the candidate source and statuses; make the minimum
   implementation pass. Re-run focused tests.
4. Regression and quality: run the full backend/scripts suite with the unchanged
   coverage gate, Ruff check/format, Bandit, `git diff --check` and a secret
   inspection. Record actual outcomes and any unavailable integration evidence.
5. Handoff: update `T11_EVIDENCE.md`, the task file, backend README, the hybrid
   tracker row and this tracker with actual evidence. Merge latest `origin/main`
   (merge commit, no rebase/force-push), push, wait for required CI, open ONE PR
   against `main`, report its URL and exact head SHA, then stop for review.

Acceptance criteria: all existing legacy tests remain green; the candidate source
returns ranks and per-source status; a valid idea with no safe keyword query is
`query_not_supported` without a qualifiers-only request; live candidates keep
public/unarchived scope without the archive 365-day or pilot gates; typed filters
cannot inject qualifiers; no raw idea, transcript or embedding is persisted.

Verification (2026-10-29, Windows/win32, Python 3.11.9):

- Baseline focused: `test_discovery.py` + `test_provider.py` -> 87 passed.
- RED: 25 failed, 78 passed (expected assertions for the missing compiler,
  ranked source, statuses and filter handling).
- GREEN focused: 163 passed for keyword candidates, discovery, provider and
  eligibility tests.
- Full suite: 729 passed, 49 skipped; coverage gate passed at 94.4% combined /
  92.3% branches (unchanged policy).
- Ruff check/format, Bandit (0 findings) and `git diff --check` passed; changed
  files were inspected for secrets and no `.env` was staged.

Limits: unit evidence uses fake providers/`httpx.MockTransport`; no live GitHub,
OAuth or Milvus call is claimed. Fusion, totals, concurrency and the versioned
route remain T12-T15. The filter character set is a safety allowlist, not a
canonical language/licence catalogue. The PR URL is recorded above; the exact
head SHA and CI are reported in the PR. No acceptance or merge is claimed here.

## Policy decisions D1, D3, D5-D8 - 2026-10-29

Owner request (verbatim):

```text
Still to decide later: the corpus cap (D1), how long data is kept (D3), backups (D5 and D6), the refresh schedule (D7) and quality thresholds (D8). I'll bring each one up when a task needs it. explain me this in simple terms and ask questions, lets decide
```

The owner chose from explicit options (question → selected answer, verbatim):

```text
D1, library size → "1k test, then 10k (Recommended)"
D3, how long old data is kept → "30 days / 90 days (Recommended)"
D5 and D6, backups → "Encrypted, external drive (Recommended)"
D7, when the automatic jobs run → "Daily cleanup + Sunday refresh (Rec.)"
D8, quality bar → "Measure first, then set (Rec.)"
D7 detail, daily cleanup time (India time) → "Late evening ~22:00"
```

Recorded in [TRACKER](execution-plans/hybrid-search/TRACKER.md#blockers-and-decisions), [READINESS](execution-plans/hybrid-search/READINESS.md#3-decision-gates) and [REQUEST](execution-plans/hybrid-search/REQUEST.md#request-and-decision-boundaries). All eight decisions are now approved; D8's numeric thresholds still need owner approval after T27. Open prerequisites: P1 rotation/revocation ownership, P2 mobile discovery foundation, P3 hardware evidence as applicable.

## Tracker sync for T11 - 2026-10-29

User request (verbatim):

```text
merge and update the tracker
```

Scope: documentation only. PR #38 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T11** ([PR #38](https://github.com/SumukhaK/open-source-projectFinder/pull/38)): exact-head acceptance of `41545f6e1e6d5add7932350a706beef72b6eec1a` ([review 5695094494](https://github.com/SumukhaK/open-source-projectFinder/pull/38#pullrequestreview-5695094494)), with [CI 40844827828](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/40844827828) passing. Merged as `0655834` on 2026-10-29. The legacy search contract is unchanged.
- **Follow-ups recorded in the task tracker for T12/T13:**
  - map a shared licence filter to both GitHub keywords (`mit`) and archive SPDX IDs (`MIT`);
  - optionally distinguish a GitHub 422 from `unavailable`.
- **Next unblocked:** T12 (fuse repository candidates; T10 and T11 merged) and T17 remain available. T13 also needs T12.

Owner follow-up request (verbatim):

```text
* T12/T13 must map licence names between the two styles: GitHub's licence filter uses names like `mit`, while the library stores `MIT`.
* GitHub rejecting a query is reported as "unavailable": that's fine for now.

update the tracker and acceptrance criteria and implemntation guide accordingly
```

Added to the [execution guide](execution-plans/hybrid-search/EXECUTION_GUIDE.md#non-negotiable-product-and-safety-rules) (one licence filter mapped to both forms), [T12](execution-plans/hybrid-search/tasks/T12-rank-fusion.md) (compare/report licences by SPDX ID) and [T13](execution-plans/hybrid-search/tasks/T13-hybrid-service.md) (single mapping table, RED tests and acceptance; GitHub 422 stays `failed`/`unavailable`).


## T17 durable runs (2026-10-29)

Base: `f2d86d14a64979391e3210dd5b9f12db9a78943c`; branch `codex/hybrid-t17-durable-runs`.
T03, T08 `952f7e2`, T16 `539d02e`, T09 `7766744` are ancestors of the base.
D7 is approved; this task persists due instants, not a scheduler.

Plan (implemented; awaiting PR review):
1. RED then GREEN: additive migration 4; unique run kind/UTC due instant; durable
   T16 partition records and atomic page/stage/retry checkpoints. Completed typed
   intervals are coverage watermarks, never a maximum timestamp that hides gaps.
2. RED then GREEN: single catalogue writer lease, heartbeat, expiry/takeover and
   increasing fence. Publication and cleanup use a process-safe operation lock
   outside SQL transactions plus fence checks inside catalogue transactions.
   Unfenced T09 calls acquire a temporary lease and the same operation lock.
3. Verify v3 migration/replay and rollback; Windows and real WSL WAL runs; full
   unchanged coverage/lint/security gates; independent implementation review.
4. Update evidence/docs, merge main if moved, push one PR, wait for CI and review.

Scope: archive_store.py migration, archive_runs.py durable operations,
archive_publication.py boundaries, central constants if necessary; tests/docs.
No GitHub acquisition, Milvus service calls, dependencies, scheduling or backfill.
Acceptance requires no duplicate run/activation, no stale writer activation or
cleanup, durable retries/checkpoints and no lost completed partition interval.


Owner T17 request (verbatim):

```text
Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T17, and execute only T17
(execution-plans/hybrid-search/tasks/T17-durable-runs.md). Read every referenced document first.

Context (verify, don't assume):
- Fetch origin/main (expected at or after f2d86d1) and create codex/hybrid-t17-durable-runs FROM it; record the
  base SHA.
- Prerequisites T03, T08 (952f7e2) and T16 (539d02e) are merged; T09 (7766744) is merged too and calls
  publish_revision.
- D7 is approved: daily privacy/removal sweep about 22:00 and full refresh Sunday 03:30 Asia/Kolkata, with
  catch-up. T17 only needs due-period uniqueness that can represent these; the scheduler itself is T23.

Scope:
- Catalogue (currently schema v3):
  - add ONE additive migration 4 for only the now-needed runs, tasks and partitions tables;
  - never edit migrations 1-3;
  - migrations must replay safely on an existing v3 catalogue.
- Persist T16 partitions by their stable DiscoveryPartition.key, using as_record/from_record, plus page/stage
  checkpoints, retry counts and retry-after times that survive process restarts.
- Leases: heartbeat, expiry and monotonically increasing fence tokens. A worker that lost its lease must be
  rejected at the catalogue publication/activation and cleanup boundaries (T08 publish_revision, _activate,
  reconcile). Even if its vector write finishes late, it can't activate, delete current data or make stale
  candidates visible.
- Keep T09's single-repository command and all existing T08/T09 tests working. If a fence parameter is added,
  explain how unfenced T09 calls stay safe.
- Coverage watermarks advance only for COMPLETED partitions.
- One active writer, short transactions, an injectable clock for tests; no wall-clock sleeps in tests.

Tests: a RED test first for each item in the task file: two workers in the same period, expiry and takeover, a
stale writer after takeover, a restart mid-page, retry-after beyond the process lifetime, and partial checkpoint
rollback. GREEN means no duplicate run or activation and no lost completed interval.
- The real WAL path must run on the WAL-fixed worker interpreter (/home/sumukha/reporadar-worker-venv, Python
  3.11.17 / SQLite 3.53.1); Windows SQLite 3.45 skips store tests. Record both runs.
- Then run the full suite, coverage (gate unchanged), ruff, bandit and git diff --check.

No GitHub calls, no T18 backfill, no scheduler or host activation (T23), no new dependencies, no change to CI
gates or quality policy. Include migration compatibility and rollback/operator notes in T17_EVIDENCE.md.
Update the T17 task file, TRACKER (Awaiting review), README and backend/README. Push, raise ONE PR against main,
wait for green required CI, report the PR URL and full head SHA, then STOP. Never merge, approve or write a
review marker. If main moves before review, merge origin/main (merge commit, no rebase), rerun checks, report
the new head.
```


T17 verification update (2026-10-30): additive migration and durability/fencing
steps implemented; independent implementation review findings fixed (atomic
split registration, delayed remote deletes/upserts and hidden SDK retries).
Linux full suite: 819 passed, 2 optional live-service skips. Windows full suite:
756 passed, 65 platform/optional skips. See T17_EVIDENCE.md for coverage, migration
rollback and the deliberately conservative immutable-payload/retired-ID rules.
No task acceptance, review marker, merge, scheduler or later task was performed.

## Tracker sync for T17 - 2026-10-30

User request (verbatim):

```text
merge and update the tracker
```

Scope: documentation only. PR #40 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T17** ([PR #40](https://github.com/SumukhaK/open-source-projectFinder/pull/40)): exact-head acceptance of `3c1c1d9371c7caa83fd71992ed6a393918fd5d3e` ([review 5708590150](https://github.com/SumukhaK/open-source-projectFinder/pull/40#pullrequestreview-5708590150)), with [CI 41010866798](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/41010866798) passing. Merged as `ca191fc` on 2026-10-30. The catalogue is now at schema v4.
- **Follow-ups recorded:**
  - **T19 (blocks its acceptance):** a README reverted to previously retired content (A→B→A) currently stays on B. T19 must add a safe generation protocol and an A→B→A regression test; added to the T19 task's RED list and acceptance criteria.
  - **T20:** compaction of run rows must preserve `MAX(fence)`; added to the T20 acceptance criteria.
- **Owner reminder delivered (T17 near merge):** before T18 starts, confirm who owns P1 rotation/revocation; T18's first real run must log per-partition query, `total_count`, `incomplete_results`, pages, IDs and split decision.
- **Next unblocked:** T18 (bounded resumable backfill; T09, T16, T17 merged; needs P1 ownership and the D1 1k sample) and T12 (fusion; may already be in progress).

## T12 rank fusion - 2026-10-30

User request (verbatim):

```text
Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T12, and execute only T12
(execution-plans/hybrid-search/tasks/T12-rank-fusion.md). Read every referenced document first.

Context (verify, don't assume):
- Fetch origin/main (expected at or after f2d86d1) and create codex/hybrid-t12-rank-fusion FROM it; record the base SHA.
- Prerequisites T10 (22295fa) and T11 (0655834) are merged. D1-D8 are approved; T12 needs no policy gate.

Scope: pure, deterministic fusion helpers with no I/O, network, Milvus or SQLite calls.
- Inputs:
  - T11 KeywordCandidates (app/services/keyword_candidates.py: rank, metadata, status/reason/retry_after);
  - archive chunk hits that have already passed T08 filter_active_hits and the T10 EligibilityService.
  Read their real types; do not change T11, T08 or T10 behaviour.
- Collapse the archive chunks to one ranked repository: its best chunk.
- Then run equal-weight RRF with k=60 over the union, keyed by numeric repo ID. Tie-breaks must be deterministic:
  best source rank, then repo ID. Results must be identical regardless of input order.
- Cap each source at 100 repositories. Never require a repository to be in both sources. Older or live-only
  results survive. Never add source totals together (total is nullable). Preserve each source's health status.
- On a card conflict, current live metadata wins. Archive snippets and provenance are attached only when that
  archive evidence is eligible and current.
- Licence (owner follow-up 2026-10-29): compare and report licences by SPDX ID (GitHub items carry
  license.spdx_id), never by GitHub's filter keyword. `mit` vs `MIT` is not a conflict, and this needs a test.
- Scores are never shown as match probabilities.
- The task file names backend/app/services/discovery.py, but main now has app/discovery.py and app/services/.
  Put the helpers in one small services module and explain the choice in the PR.

Tests: a RED test first for each item in the task file (GitHub-only, archive-only, common IDs, many chunks per
repo, equal scores, metadata conflicts, invalid archive evidence, repeated input order) plus the licence case.
Include a hand-computed RRF fixture. Then GREEN; then run the full backend/scripts suite, coverage
(gate unchanged at 90/80), ruff check/format, bandit and git diff --check.

No T13 orchestration, T14 cursor, T15 route, configurable ranker, popularity rerank or persistence of ideas.
Update the T12 task file, T12_EVIDENCE.md, TRACKER (Awaiting review), README and backend/README with real
evidence. Push, raise ONE PR against main, wait for green required CI, report the PR URL and full head SHA,
then STOP. Never merge, approve or write a review marker. If main moves before review, merge origin/main
(merge commit, no rebase), rerun the checks and report the new head.
```

Status: Awaiting review. Branch `codex/hybrid-t12-rank-fusion`, base
`f2d86d14a64979391e3210dd5b9f12db9a78943c` (fetched `origin/main`). T10
(`22295fa`) and T11 (`0655834`) are verified merged; D1-D8 are approved and T12
needs no policy gate.

Phased plan:

1. Write `backend/tests/test_rank_fusion.py` first and record the expected RED
   assertions for GitHub-only, archive-only, common IDs, chunk collapse, equal
   scores, hand-computed RRF, metadata conflicts, invalid archive evidence,
   input-order independence, source caps/health and the SPDX licence case.
2. Add one pure helper module, `backend/app/services/rank_fusion.py`, because
   `app/services/` is the existing service layer and `app/discovery.py` is the
   legacy router. It imports the real T10 `ArchiveEvidence` and T11
   `KeywordCandidates` types but performs no I/O.
3. Implement archive chunk collapse, per-source caps, equal-weight RRF (k=60),
   deterministic ordering, live-wins metadata, SPDX licence reporting and
   source-health preservation. Do not modify T08/T10/T11 behaviour.
4. Run focused tests, the full backend/scripts suite, the unchanged coverage
   gate, ruff check/format, bandit, `git diff --check` and a secret inspection.
5. Update `T12_EVIDENCE.md`, the T12 task, hybrid tracker (Awaiting review),
   root README, backend README and this tracker; commit only task files; push
   and raise one PR against `main`. Stop for independent exact-head review.

Acceptance criteria: hand-computed RRF fixtures agree with ranks; the union
contains GitHub-only, archive-only and common repositories; archive chunks
produce one card per repository using the best chunk; equal scores break by
best source rank then numeric repo ID; reversed input order is identical; each
source is capped at 100 repositories; source totals are not added (`total` is
null); source health is preserved; live metadata wins conflicts; archive
snippets/provenance appear only for eligible current evidence; licence values
are SPDX IDs and case-only differences are not conflicts; scores are documented
as RRF values, not match probabilities. No T13+ orchestration or persistence.

Progress as of 2026-10-30: all five phases complete. `backend/app/services/
rank_fusion.py` is the one pure helper over the real T10 `ArchiveEvidence` and
T11 `KeywordCandidates` types; it performs no HTTP, Milvus, SQLite or file
access. Archive chunks collapse to the best chunk per numeric repository ID,
each source is capped at 100 repositories, and equal-weight RRF (k=60) orders
the ID-keyed union by score, best source rank then numeric ID. Live metadata
wins conflicts, invalid archive evidence is dropped, licences are compared as
SPDX IDs with case-only differences accepted, source health is preserved and
`total` stays null. Verification: RED 14 failed with an empty-union skeleton
before implementation; GREEN 14 passed; affected existing tests 89 passed; full
backend/scripts suite 743 passed, 49 skipped, 1 warning; unchanged coverage gate
passed at 94.5% combined / 92.4% branches; Ruff check/format, Bandit (0 findings)
and `git diff --check` clean; changed files inspected and no `.env` staged. Main
moved to `1479b8f` (T17) before the PR; `origin/main` was merged with a merge
commit and the checks reran on the merged tree: 770 passed, 65 skipped,
coverage 94.5% combined / 92.2% branches. See
[T12 evidence](execution-plans/hybrid-search/T12_EVIDENCE.md). Status: Awaiting
exact-head CI and trusted review; no acceptance, review marker or merge.

Rollback: revert the T12 commit. There is no migration, stored data, route or
configuration change; the legacy endpoint and T08/T10/T11 remain untouched.

## Tracker sync for T12 - 2026-10-30

User request (verbatim):

```text
merge and update the tracker
```

Scope: documentation only. PR #42 was merged by the reviewed-merge workflow on its exact reviewed head before this sync.

- **T12** ([PR #42](https://github.com/SumukhaK/open-source-projectFinder/pull/42)): exact-head acceptance of `1aeb8b11f1ca0af56e8646edb7b793dfdbf5f923` ([review 5708907208](https://github.com/SumukhaK/open-source-projectFinder/pull/42#pullrequestreview-5708907208)), with [CI 41013241575](https://github.com/SumukhaK/open-source-projectFinder/actions/runs/41013241575) passing. Merged as `aec996f` on 2026-10-30. Pure helper; no route or I/O.
- **Follow-ups added to T13's RED list and acceptance:**
  - a `license_conflict` card shows the live licence and drops the archive snippet;
  - `archive_status` must come from the real Milvus/T10 outcome.
- **Next unblocked:** T13 (orchestrate hybrid retrieval; T02, T07, T10, T11, T12 merged) and T18 (bounded backfill; needs P1 rotation ownership confirmed).

## T30 upkeep task added - 2026-10-30

Owner request (verbatim):

```text
Two notes for T13 (not blockers), similarly if we have notes piled up which could help us improve our system, combine them and make an upkeep or update task and add it to the tracker and as each tasks gets marked done add notes if required, once we implemnt whole task list we will take up this upkeep/update so that we improve system overall at one shot
```

Recorded as [T30](execution-plans/hybrid-search/tasks/T30-upkeep.md), after T29 in the [task tracker](execution-plans/hybrid-search/TRACKER.md):

- **Backlog (T30 owns):** U1-U9, gathered from the accepted reviews of T04, T05, T07, T09 and T11 and re-checked against current main: Milvus adapter literals (ordinal bound, dimension), `close()` guard, inline-HTML paragraph loss in chunking, snippet truncation, collection creation in preflight, GitHub 422 reason, single token copy, measured decompression bound.
- **Verify closed (other tasks own):** notes already written into T13, T18, T19 and T20 acceptance criteria, plus the P1 ownership and deepmerge-expiry operational checks. T30 confirms each is closed.
- **Process:** [REVIEW_CHECKLIST](execution-plans/hybrid-search/REVIEW_CHECKLIST.md) now says each post-merge sync adds non-blocking notes to T30 (or to the owning task plus T30's verify list).
- T30 runs after T29 in small slices (the chunker change on its own), each with normal TDD, review and merge.


## T18 bounded backfill — Phase A (2026-10-30)

Base `d6927f4ea8fe18ead3fcff2927ebe4ed62583faf`; branch
`codex/hybrid-t18-backfill`. Verified ancestor prerequisites: T09 `7766744`,
T16 `539d02e`, T17 `ca191fc`. Phase B requires the owner's exact approval
"T18 real run approved"; it is not authorized by Phase A.

Plan (tests first, in progress):
1. Add bounded worker-only search and per-request accounting hooks to the T04
   reader. Extend T09 with an optional lease and progress hook, preserving its
   existing single-repository behavior. Test fake HTTP and leased publication.
2. Add migration 5 without altering migrations 1-4: durable backfill run state,
   page inbox/log events and numeric-ID outcome ledger. Build a serial command
   using T16 partitions/T17 add_split/leases. Checkpoint before/after acquisition
   and publication; deduplicate across partitions and recover committed outcomes.
3. Enforce 1,000 candidate maximum, exact D2 allowlist, queue/partition/byte/disk
   bounds and independent header-driven search/REST headroom. Persist long waits;
   stop on invalid credentials. Test every crash/pause boundary, counts and JSONL.
4. Run offline Linux/Windows regression, unchanged coverage, lint/security and
   independent implementation review. Update docs to In progress: real run pending;
   create one PR, wait for CI, then stop for explicit Phase B authorization.

Production ownership: core/archive_store.py (additive migration), core/config.py
(only T18 settings/constants), integrations/archive_github.py (worker reader),
workers/archive.py (T09/CLI), workers/backfill.py (new). Do not edit T13 service,
API or tests. Shared documentation edits append T18 records without removing main.
No Docker/Milvus/model startup, real GitHub requests or application closing in A.

### T18 owner request (recorded scope)

```text
Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T18, and execute only T18
(execution-plans/hybrid-search/tasks/T18-backfill.md). Read every referenced document first. T13 is being built
in parallel on another branch; do not touch its files.

Context (verify, don't assume):
- Fetch origin/main (at or after d6927f4) and create codex/hybrid-t18-backfill FROM it; record the base SHA.
- Merged prerequisites:
  - T09 single-repository ingest (7766744);
  - T16 partition planner (539d02e);
  - T17 runs/checkpoints/fenced leases (ca191fc). The catalogue is at schema v4.
- Approved decisions:
  - D1: a 1,000-repository sample first. 10,000 only after measured disk/RAM/latency AND a separate owner OK.
  - D2: store only MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, 0BSD, Unlicense, CC0-1.0. Everything else
    is skipped and counted.
  - D4/D7 apply later, in T19/T20/T23. T18 is a manually started command, not a scheduler.

PHASE A: implement and verify with fakes only.
- A resumable worker command (for example `python -m app.workers.archive backfill --cap 1000`) that:
  - creates or resumes one T17 run, claims a lease and heartbeats it;
  - plans with T16 and registers splits through T17 add_split;
  - pages GitHub search serially with checkpoints;
  - ingests each eligible repository through the existing T09 path, passing the lease to publish/reconcile;
  - marks partitions completed only when fully processed.
- Budgets: separate REST and search budgets from actual headers with about 20% headroom; long waits persist as retry_at and exit cleanly; invalid credentials stop immediately; stop at cap, disk minimum or queue bound; duplicate IDs are ingested once.
- Report discovered, eligible, skipped by reason, published, unchanged, failed, bytes, requests, deferred/unresolved partitions and language/activity/star distributions. Coverage is curated or partial, never complete year.
- Log each partition query, total_count, incomplete_results, pages read, IDs returned and split/unresolved decision as sanitized JSON-lines.
- Tests: RED first for crashes, caps/quota/disk, 429/secondary limits, incomplete discovery, duplicate IDs, invalid credentials, partition log and licence skip counts; then GREEN, full suite, coverage, ruff, bandit and diff check.
- Phase A must not start Docker, Milvus or the model, call real GitHub or close apps.
- Update T18 task/evidence/tracker/README docs, push one PR, wait for green CI, report it and stop. Do not start Phase B until the owner explicitly replies "T18 real run approved".

Never merge, approve or write a review marker. No scheduler/host activation, weekly refresh, retirement, 10k expansion, new dependencies, CI gate or quality-policy changes.
```

Counting contract: cap bounds distinct candidate IDs admitted to the sample,
including skips; this cannot accidentally ingest more than 1,000. Page logs keep
all returned IDs and show excluded/deferred work. Outcomes and distribution are
once per admitted numeric ID. Request attempts and observed responses/bytes are
separate; interrupted requests are reported uncertain, never invented successes.
No claim of exact remote network delivery across a process kill. Coverage is
curated or partial only; moving GitHub pages are not a complete-year snapshot.

## T13 hybrid orchestration - 2026-10-30

User request (verbatim):

```text
Execute T13 only. Follow AGENTS.md and execution-plans/hybrid-search/EXECUTION_GUIDE.md.
Verify all listed prerequisites are MERGED into main and required decisions are
approved; stop dependent work if missing. Read current code/tests before editing.
Preserve unrelated work. Fetch origin main and create branch
codex/hybrid-t13-hybrid-service FROM origin/main; record base SHA.
Use Ponytail discipline: minimum complete, human-readable code, existing patterns
and standard library first, no speculative abstractions or unrelated changes.
For behavior, write and RUN meaningful failing tests FIRST (RED), implement the
minimum code (GREEN), then refactor and run affected tests/lint/type/security checks.
Documentation-only changes use relevant static checks; do not invent behavioral RED.
Implement only the scope and acceptance criteria below. Do not lower CI gates,
add security exceptions or claim unrun real-server/hardware checks passed.
Update relevant docs and tracker to Awaiting review with actual evidence.
Commit explicit task files, push this branch, and RAISE ONE PR AGAINST main.
Return PR URL, full head SHA and verification/limits; STOP AND WAIT FOR REVIEW.
Do not self-accept, write a review marker, merge or start the next task.
Address review changes on this PR, rerun affected checks and await fresh head review.
```

Context verified: `origin/main` was fetched at `d6927f4ea8fe18ead3fcff2927ebe4ed62583faf` and the branch was created from it. Prerequisites T02 (`e400076`), T07 (`21e6db3`), T10 (`22295fa`), T11 (`0655834`) and T12 (`aec996f`) are merged. D1-D8 are approved; production serving remains gated by D4 and the T15 route.

Scope: one internal orchestration service, no route and no cursor.

- `backend/app/services/hybrid_search.py` provides `HybridSearchService(settings, github, embeddings, vectors, eligibility, *, executor=None)` and `async search(token, idea, *, language=None, license=None) -> HybridSearchResult`. The task proposed `services/discovery.py`; main already has the legacy router at `app/discovery.py`, so a service module keeps that route untouched.
- Live calls T11 `GitHubKeywordCandidates.search`; archive embeds the full idea with T02 (`kind="query"`), searches T07 `MilvusAdapter.search` from 200 chunks with bounded repository overfetch up to 1,000, then runs T08 `filter_active_hits` inside T10 `EligibilityService.check`.
- T12 `fuse_candidates` produces the fused list; a `license_conflict` card keeps the live licence and drops the archive snippet/provenance.
- One 8-second monotonic deadline funds admission, embedding, GitHub, Milvus and validation with `min(remaining, setting)`. T07 is bounded caller-side with `asyncio.wait_for`; native cancellation is not claimed.
- `BoundedExecutor` (thread pool plus outstanding-slot semaphore) keeps blocking work off the event loop and caps abandoned work. A full executor returns busy instead of queueing forever; admission returns an explicit `busy` result.
- Real archive status is derived (`failed`/`incomplete`/`ok`), never assumed. Complete-empty plus complete-empty is definitive `empty`; partial verified hits are `degraded`; partial zero hits are `incomplete`; a missing index is distinct from an empty index. T02 `UnsupportedInput`/`EmbeddingError` degrades the archive branch, not the request. GitHub 422 keeps `failed`/`unavailable` and archive results still serve.
- One `LICENSE_FILTERS` table maps a typed value to the GitHub keyword and SPDX ID; unmappable values raise before either source runs. Language is passed to both sources.
- Logging is one `reporadar.hybrid` line with counts, statuses and duration only.

Phased plan and completion:

1. Read prerequisites, config, callers and tests; fetch `origin/main`, record base, create branch. Complete.
2. Write the RED suite in `backend/tests/test_hybrid_search.py` with fakes/barriers and no network. Complete: initial run failed at import (`ModuleNotFoundError`) for the new module.
3. Implement the service, executor, licence table and status derivation; add `HYBRID_*` settings and a validator; add placeholders to `.env.example`. Complete.
4. Run focused and affected tests, the full backend/scripts suite, the unchanged coverage gate, Ruff, Bandit, `git diff --check` and a secret inspection. Complete.
5. Update `T13_EVIDENCE.md`, the T13 task, the hybrid tracker, root README, backend README and this tracker; commit explicit task files, push and raise one PR against `main`. Complete; awaiting exact-head CI and trusted review.

Acceptance criteria and actual verification:

- Two healthy sources invoked concurrently: proven with a two-party barrier test.
- Definitive empty only when both complete `ok` and empty: covered with complete-empty vs incomplete/failed variants.
- Partial verified hits degraded and partial zero hits incomplete: covered, including GitHub 422 and unsupported live query with archive hits.
- Archive status derived from Milvus/T10 outcome: covered for missing, unavailable and incompatible index vs empty index, validation failure, partial validation and unverifiable hits.
- Licence mapping from one table and unmappable rejection with no source call: covered for `mit`/`MIT` and `apache-2.0`/`Apache-2.0`.
- `license_conflict` drops the archive snippet and keeps the live licence: covered.
- Disconnect and overload cannot grow an unbounded backlog: covered with outstanding-slot assertions.
- No raw idea persisted or logged: covered by a log-capture test.

Verification evidence (2026-10-30, Windows, Python 3.11.9, worktree venv): RED import failure; GREEN 35 passed; affected existing tests 198 passed; full backend/scripts suite 805 passed, 65 skipped, 1 warning; unchanged coverage gate 93.8% combined / 91.6% branches; Ruff check and format clean; Bandit 0 findings; `git diff --check` clean; changed-file secret scan found no credential-like values and only the placeholder `backend/.env.example` changed. Real-stack run not run (deferred to T26): no Docker, Milvus, embedding model or live GitHub call. See [T13 evidence](execution-plans/hybrid-search/T13_EVIDENCE.md). Status: Awaiting review; no acceptance, review marker or merge.

Rollback: revert the T13 commit. There is no migration, stored data, route or scheduled job to undo. The new `HYBRID_*` settings are inert without a caller; T02/T07/T08/T10/T11/T12 and the legacy endpoint remain unchanged.

## Tracker sync for T13, T18 Phase A and the dependency gate - 2026-10-31

Owner request (verbatim): "yes merge them and update the tracker and readme"

- [PR #46](https://github.com/SumukhaK/open-source-projectFinder/pull/46) → `7c265de`: four owner-approved npm exceptions (glob 7.2.3/13.0.6 GHSA-3g3m-2fjr-6pw4, minimatch 3.1.5/10.2.6 GHSA-g3hv-75wg-m249), all dev/build-only, expiring 2026-11-30. These unblocked the Dependency audit.
- [PR #45](https://github.com/SumukhaK/open-source-projectFinder/pull/45) T13 → `74de757`. Review fixes were made in `63aab40`, and CI was green at `a046b5b`.
- [PR #47](https://github.com/SumukhaK/open-source-projectFinder/pull/47) T18 Phase A → `aa5db53`. Review fixes were made in `62bd75f` and `5ad9e67`. Main was merged in as `ee4954f` (keeping both T13 and T18 sections of this file), and CI was green at that head.
- Both were squash-merged directly on the owner's instruction, not through the reviewed-merge workflow. T18 stays unaccepted until Phase B (approved real 1k sample and the T16 per-partition real-search log) is reviewed.
- Updated: hybrid [TRACKER](execution-plans/hybrid-search/TRACKER.md), T13/T18 task status, root README and backend README.

## T14 fused snapshot cursors - 2026-11-01

User request (verbatim):

```text
PR merged. well done. now Read execution-plans/hybrid-search/OPENCODE_PROMPT.md, replace TASK_ID with T14, and execute only that task. Read all referenced documents, follow its instructions, raise a PR, then stop and wait for review.
```

Context verified: `origin/main` was fetched at `c4e320424f2859f325b2b21e30dcc34e20e2f351` and the branch `codex/hybrid-t14-fused-cursors` was created from it. Prerequisite T13 (`74de757`) is merged. T14 needs no new policy decision; production serving remains gated by D4 and the T15 route.

Scope: one internal pagination module, no route and no schema change.

- `backend/app/services/fused_cursor.py` provides `HybridPager(service, settings, *, now=None, revalidate=None)` with `async first_page(token, idea, *, account, page_size, generation, language=None, license=None)` and sync `next_page(*, account, idea, cursor, page_size, generation, language=None, license=None)`. The task file proposed helpers; main already has the T13 service, so the pager wraps it without changing `hybrid_search.py`. Construction requires a callable `revalidate` (fail closed).
- One snapshot keeps at most 200 fused cards for 300 s. `HYBRID_CURSOR_CACHE_SIZE` (256) bounds all snapshots and `HYBRID_CURSOR_CACHE_PER_ACCOUNT` (8) bounds one account, using insertion-order eviction under a `Lock`. `page_size` is bounded to 1-200.
- Cursors are URL-safe `body.signature` HMAC-SHA256 tokens over canonical JSON with exactly `{"v","sid","acc","q","f","g","exp","off"}`. They bind the account, keyed HMAC-SHA256 idea/filter digests, model/ranking `generation`, snapshot ID, expiry and offset, and contain no idea, transcript, query embedding or repository list.
- `next_page` never calls either source again, so a recovered source cannot splice into the stored ranking. Later pages call the required `revalidate` callable on only their own window; removed cards shorten the page and `off` advances by the examined count. `next_page` is synchronous, so T15 must run it off the event loop with the remaining deadline and adapt fused cards to T10 `EligibilityService.check` input.
- `CursorInvalid` covers tampering, cross-account/query/filter/generation use, wrong payload shapes and out-of-range offsets. `CursorExpired` covers expiry, eviction and restart. An empty or short `HYBRID_CURSOR_SIGNING_KEY` refuses pager construction (fail closed).
- An empty fused result stores nothing and returns no cursor; degraded/incomplete provenance is copied to every later page.

Phased plan and completion:

1. Read prerequisites, config, callers and tests; fetch `origin/main`, record base, create branch. Complete.
2. Write the RED suite in `backend/tests/test_fused_cursor.py` with fakes and a fixed clock. Complete: 37 failed, 4 passed against a stub (the 4 passes only exercised trivial stub paths).
3. Implement the pager, store, codec and settings; add placeholders to `.env.example`. Complete.
4. Harden the security-boundary tests (tamper shapes, cross-snapshot binding, cache expiry, store limits) and keep the suite deterministic. Complete: 52 focused tests pass.
5. Run focused/affected/full suites, the unchanged coverage gate, Ruff, Bandit, `git diff --check` and a secret inspection; update evidence, README, the T15 handoff, the hybrid tracker and this tracker; commit explicit files, push and raise one PR against `main`. Complete; awaiting exact-head CI and trusted review.

Acceptance criteria and actual verification:

- Snapshot order is paginated without duplicates or rank splicing: covered by full-coverage and repeat-page tests.
- Cursor binds account, idea, typed filters, generation, expiry and offset: covered by binding, tamper, out-of-range and cross-snapshot tests.
- Tampering, wrong key, eviction and restart fail closed: covered by seven tamper shapes, a foreign signing key and restart/eviction tests.
- Snapshots are bounded in total and per account: covered by limit, eviction and concurrent-write tests.
- No idea or embedding is stored or signed: covered by a representation and payload scan.
- Visibility changes shorten later pages and a recovered source never splices: covered with an injected revalidator and a changed fake service.

Verification evidence (2026-11-01, Windows, Python 3.11.9, worktree venv): RED 37 failed / 4 passed against a stub; GREEN focused 41 passed, then 52 after hardening tests; affected suite 167 passed; full backend/scripts suite 899 passed, 65 skipped, 1 warning; unchanged coverage gate 93.8% combined / 91.4% branches with the new module at 98.5%; Ruff check and format clean; Bandit 0 findings; `git diff --check` clean; changed-file secret scan found no credential-like values and only the placeholder `backend/.env.example` changed. Real-stack run not run (deferred to T26): no Docker, Milvus, embedding model or live GitHub call. See [T14 evidence](execution-plans/hybrid-search/T14_EVIDENCE.md). Status: Awaiting review on [PR #49](https://github.com/SumukhaK/open-source-projectFinder/pull/49); no acceptance, review marker or merge.

Limits: snapshots are process-local, so cursors do not survive a restart or span API hosts; there is no exact global total; T15 must run `next_page` off the event loop with the remaining deadline and adapt fused cards to T10 `EligibilityService.check` input.

Review fixes (2026-11-01): keyed idea/filter digests with HMAC-SHA256 under the signing key (constant-time comparisons kept), an explicit required `revalidate` callable with no stored-metadata default, and `page_size` bounded to 1-200. RED 6 failed / 1 passed; GREEN 59 focused, 96 for the requested `test_fused_cursor` + `test_hybrid_search` pair, full 906 passed / 65 skipped, coverage unchanged 93.8% / 91.4% (module 98.5%); Ruff, Bandit and `git diff --check` clean.

Rollback: revert the T14 commit. There is no migration, stored data, route or scheduled job to undo. The `HYBRID_CURSOR_*`/`HYBRID_SNAPSHOT_*` settings are inert without a caller; T13 and the legacy endpoint remain unchanged.

## Tracker sync for T14 - 2026-11-01

Owner request (verbatim): "if its good merge and update the tracker and give me prompt for next task"

- [PR #49](https://github.com/SumukhaK/open-source-projectFinder/pull/49) T14 → `5d1b404`, squash-merged on the owner's instruction after Claude's re-review of `32a11e1`. CI was green.
- Updated the hybrid [TRACKER](execution-plans/hybrid-search/TRACKER.md), the T14 task status, the root and backend READMEs, and [T30](execution-plans/hybrid-search/tasks/T30-upkeep.md):
  - new U10: cursor/digest key domain separation;
  - new verify-closed row: T15 wires the T10 revalidator.
- Next: T15 (authenticated versioned hybrid search API), which T14 unblocks.

## Voice assistant plan - 2026-11-05

Owner request (verbatim): "user uses their voice to tell us what they are looking for and we have STT, speech to text on our backend that trnslate it into text and streams tokens to LLM which searches github api and our db at the same time and then uses TTS, text to speech to convert it into voice response and a list of data to the user, if user has turned off voice output on their app, list is there on UI anyways, voice will just give sumary of search results in voice while list shows the results found. i have free 200$ credit in deepgram so i was planning on using it for the project"

Agreed after review in the project thread:
- Hold-to-talk with an HTTPS clip upload first; WebSocket streaming only if latency needs it; no WebRTC. No voice code existed before, so nothing migrates.
- The list comes from the existing hybrid search route; the LLM only tidies the query and summarises the listed results, with a grounding check.
- Deepgram for speech to text and text to speech, called only from the backend (supersedes the earlier native-speech, no-paid-keys item).
- LLM: no frontier model; Ollama locally (small, then larger), then Cloudflare Workers AI open models up to about 30B. Owner: "keep things configurabale and switching shouldnt cause any surprises" — settings profiles, versioned prompts, startup validation, labelled replies and switching only through evals.
- VD4 and VD5 approved the same day: spoken summaries on for voice searches only; the owner's existing Cloudflare token as `WORKERS_AI_ACCOUNT_ID`/`WORKERS_AI_API_TOKEN` in the laptop's ignored `backend/.env`. The owner delegated UI/UX decisions ("whatever u recommend is fine by me"): Home/Profile bottom bar first (P3), Profile › Voice toggle, visible mic button, in-context explanations ([docs/VOICE_UX.md](docs/VOICE_UX.md)).

Recorded in [docs/VOICE_ASSISTANT_ARCHITECTURE.md](docs/VOICE_ASSISTANT_ARCHITECTURE.md), [execution-plans/voice-assistant](execution-plans/voice-assistant/README.md), README, REQUIREMENTS, SCOPE and the architecture diagrams. The hybrid archive plan is unchanged; T18 Phase B still awaits the owner's approval.

## Voice permission sheet fix — 2026-11-08

Owner request (verbatim):

> Bug fix (mobile, small): in mobile/src/features/discovery/use-voice-input.ts start(), after `await AudioModule.requestRecordingPermissionsAsync()` the code returns on `op.cancelled || !op.held` BEFORE updating permission state and showing the denied sheet. On Android the system prompt ends the hold, so a denial never shows the "denied" sheet. Fix: always setPermission(...) and, when not granted, setSheet('denied') unless op.cancelled; only the recording path should require op.held. Granting mid-prompt must still not start recording (user holds again). RED test first: permission prompt resolves after release -> denied sheet shown; granted after release -> no recording, permission shows Allowed. Run full mobile gates, branch codex/voice-permission-sheet-fix from origin/main, one PR, stop for review.
> Resource note: tests only, no emulator/Gradle/Docker/Ollama.

Base: `9b8272fc801ad332f3a3a47dd89a8c9c7c2cb205`. Plan: reproduce both
late permission outcomes with deferred promises (RED); move only the released-hold
guard below permission handling (GREEN); run mobile coverage, typecheck, lint and
all-platform export; raise one PR. Preserve cancelled-operation protection.
Status (2026-11-10): merged as PR #79 (`9db8edb`) after review; CI green. RED: both new cases failed, 21 existing lifecycle tests passed. GREEN: 23 lifecycle tests passed. Full verification: 208 tests / 18 suites including authentication integration; unchanged coverage gate, typecheck, lint, all-platform Expo export and diff check passed. Initial full runs hit an existing consent-test timeout and backend-startup readiness timeout; final unchanged run passed after backend import was checked (2.77 seconds). No device run or merge. Latest main docs merged without conflicts.

## T30 U10 cursor/digest separation — 2026-11-10

Owner requirement: execute U10 ahead of T29 in an isolated worktree; raise one PR
and stop for review. U11 waits until the reviewer confirms U10 is merged.
Base: `d90fab154c8b8ddd38bbfd29e4cf5f5578dd12f0`.
Plan: prove same-byte digest/signature interchangeability (RED), prefix only digest
inputs with `b"digest:"` (GREEN), verify cursor/privacy regressions and full backend
quality gates, then request review. No configuration, dependencies or other upkeep.
Status: awaiting review. RED: two expected assertion failures. GREEN: 126 focused
tests and 1080 full-suite tests passed (65 Windows skips); coverage, Ruff, Bandit
and diff gates passed. See [U10 evidence](execution-plans/hybrid-search/T30_U10_EVIDENCE.md).

U10 implementation request (verbatim):

> Problem: one key both signs cursors and computes the HMAC idea/filter digests. Intended change: add domain separation (e.g. prefix the digest input with b"digest:", or derive two subkeys from the one configured key). Invalidating live cursors is acceptable; they last five minutes.
>
> Ponytail discipline: the smallest readable change, standard library hmac/hashlib, no new dependency, no config knob, no unrelated refactor.
>
> TDD: write and RUN a failing test FIRST showing the current defect: a cursor signature and an idea/filter digest over the same bytes are interchangeable, or are computed with the same undifferentiated key. Then implement the minimum change, and add or keep tests that:
> - cursors still round-trip;
> - tampered or expired cursors are still rejected;
> - digests stay stable for the same input and differ from cursor signatures;
> - no raw idea text is persisted or logged.

## T30 U1-U3 Milvus adapter fixes merged — 2026-11-11

[PR #90](https://github.com/SumukhaK/open-source-projectFinder/pull/90) was reviewed by Claude and squash-merged as `f4983e7`. The adapter now derives the chunk-ordinal bound from `ARCHIVE_MAX_CHUNKS` and the vector size from the embedding manifest, and `close()` is safe without a client. The generation fingerprint is unchanged, so no re-ingest is needed. Open T30 backlog: U4-U9, U11, U12 and U15-U18.

## T30 U11 build waiters merged — 2026-11-11

[PR #93](https://github.com/SumukhaK/open-source-projectFinder/pull/93) was reviewed by Claude and squash-merged as `b0a1981`. Requests that arrive during the lazy hybrid build no longer hold a server thread on the build lock; they get the live-only fallback or the retryable "Search is starting" 503 at once. Open T30 backlog: U4-U9, U12 and U15-U18.

## T20 suppression and retirement merged — 2026-11-11

[PR #92](https://github.com/SumukhaK/open-source-projectFinder/pull/92) was squash-merged as `a454b98` after an independent review and one round of fixes (retention under the writer lease, keeping the refresh runs T19b depends on, and rotating daily re-checks). The `retire` sweep hides unsafe repositories at once, purges their local text, rows and vectors in bounded steps, keeps a content-free suppression ledger outside backups, and applies 365-day expiry plus 30/90-day retention. T21 (backups) is next and needs the owner to approve installing restic and to connect the external drive.

## T21 encrypted backups merged — 2026-11-11

[PR #96](https://github.com/SumukhaK/open-source-projectFinder/pull/96) was squash-merged as `5622403` after an independent review and one fix (leftover plaintext from a killed run is now cleaned up). The owner changed D6: backups go to an encrypted restic repository inside their Google Drive for desktop sync folder instead of an external drive. The first real export still needs restic installed inside WSL, plus the owner creating the password file and running `restic init`. T22 (restore) is next.

## T21 first real backup — 2026-11-12

The first real encrypted backup ran into the owner's Google Drive sync folder and `backup --verify` matched all 405 files; the folder holds only encrypted restic files (about 1.8 MB). [PR #98](https://github.com/SumukhaK/open-source-projectFinder/pull/98) fixed a CLI crash after a successful backup and was merged as `37d056f`. Run `backup` after each weekly refresh until T23 automates it. T22 (restore) is next.

## T30 U5 and U6 merged — 2026-11-12

[PR #100](https://github.com/SumukhaK/open-source-projectFinder/pull/100) was squash-merged as `69e9cab` after an independent Claude review: archive snippets that were cut mid-word now end on a whole word with "…" when served, and the app labels them "README excerpt". Stored Milvus rows are unchanged, so no re-ingest is needed. [PR #101](https://github.com/SumukhaK/open-source-projectFinder/pull/101) was squash-merged as `85ee3cb` after an independent Claude review: the worker no longer creates a missing Milvus collection; a fresh environment runs `python -m app.workers.archive init-collection` once. Open T30 backlog: U4, U7-U9, U12 and U15-U18.

## T22 restore into quarantine merged — 2026-11-12

[PR #102](https://github.com/SumukhaK/open-source-projectFinder/pull/102) was squash-merged as `5bd2046` after an independent Claude review. `restore` unpacks a backup into a private quarantine and makes it ready only after every hash, schema and model check passes, the current suppression ledger is reapplied, and suppressed or ineligible repositories are purged; a missing or stale ledger, or older-format rows, trigger a GitHub re-check by numeric ID. `restore --activate` rebuilds and reads back the vectors before swapping the archive in. The first real restore of the owner's Drive backup dropped all 206 older-format repositories; that was fixed before merge, and the rerun kept 204 and purged 2 that are now archived on GitHub. No real activation has run. The fence/tombstone carry-over is T30 U20. T23 (scheduling) is next.

## T23 host scheduling merged — 2026-11-12

[PR #105](https://github.com/SumukhaK/open-source-projectFinder/pull/105) was squash-merged as `9667ea5` after an independent Claude review. `python -m app.workers.schedule run weekly` runs `refresh` (cap 0) then `backup`; `run daily` runs `retire`; `status` shows each job's due period, missed runs, next due time and last success. Two Windows Task Scheduler templates (`infra/scheduler`) start it in WSL every Sunday 03:30 and every day 22:00 India time, catch up after a missed window, and let only one job run at a time. Both are registered on the laptop **disabled**; one real daily run through Task Scheduler passed (2 archived repositories purged). Before enabling, move the worker checkout the tasks point at to `main`. Enabling needs the owner's approval, along with the open question of keeping Milvus running for the daily sweep. Until then, keep running `backup` by hand after each weekly refresh.

## Codebase audit and cleanup — 2026-12-23

End-to-end audit of backend and mobile for dead code, unused imports and dependencies, duplication and practice issues (Ruff with extended rules, Vulture, a test-only-reference scan, knip, ESLint, tsc and a manual read). Applied in one cleanup PR: removed the legacy keyword-only `POST /projects/search` route (no client used it), removed production-unused `DiscoverySelection`, `dedupe_repository_ids` and `ArchiveGitHubReader.acquire_by_id`, made backfill/refresh and the CLI use the central `ARCHIVE_BACKFILL_CAP` (D1) instead of literal 1000s, small exception-chaining and unused-variable fixes, moved the mobile summary and voice clients into `features/discovery/api/`, deduplicated the mobile 401 sign-out handling and dropped the redundant `react-test-renderer` dev dependency. Larger refactors (splitting `DiscoveryScreen`, widening the Ruff rule set) are listed in the PR as follow-ups, not done.
