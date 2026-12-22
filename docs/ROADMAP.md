# Implementation roadmap

The student-facing demo is available. Student identities are isolated. Observed reports require a campus-specific analyst grant. Build one working student journey before adding collaboration or external providers. Each phase depends on the preceding gate. Record evidence in the phase handoff.

## Planning

- [x] Document the product, architecture, contracts and test plan for F01–F10.
- [x] Record project rules and per-task verification requirements in [AGENTS.md](../AGENTS.md).

## Phase 0 — Reproducible foundation

- [x] Scaffold workspaces, pin runtimes and lock dependencies. Document local setup and environment variable names.
- [x] Add PostgreSQL and Supabase migrations, repeatable demo seeds and readiness checks.
- [x] Verify fixture and PostgreSQL catalogue reads, coupon pricing, weekly mess menus and row isolation.
- [ ] Verify hosted Supabase deployment with a dedicated project.
- [x] Build the responsive shell, design tokens, demo labels, navigation and feature preview routes.
- [x] Connect the typed client to FastAPI liveness through a fixed proxy with error handling and retry.
- [x] Add local development scripts and API container configuration.
- [x] Add session proxy, protected student routes, guest isolation, registration, login and onboarding.
- [x] Add analyst identities and scope checks.
- [x] Configure CI for Pytest, Vitest, Playwright, linting, type checks, import validation, contract drift and production build.

Gate — a clean checkout starts without cloud credentials. A second student cannot read the first student’s data.

## Student-facing demo

- [x] Build the responsive home, campus selector, personalised greeting, discovery filters, saved dishes and assistant with editable preferences and Surprise me.
- [x] Connect the catalogue and weekly mess data. Use stateless backend previews for match explanations, group consensus and final basket costs.
- [x] Add account profile, meal plans, simulated checkout, receipt, order history and weekly spending.
- [x] Add a clearly labelled 30-day analytics fixture with chart, table and date range controls.
- [x] Exercise student journeys at mobile, tablet and desktop widths, including retry, empty and constrained-cart states.

## Phase 1 — First recommendation (F01–F04)

- [x] Build local profile, campus selection and editable filters with basic English and Hinglish parsing.
- [x] Implement demo-v2 basket fees, coupons, eligibility, normalized six-component scores and grounded explanations.
- [x] Rank up to three single dishes or same-restaurant pairs. Connect refinement, budget optimization and Surprise Me with explicit empty-state recovery.
- [x] Deliver discovery cards, cheapest-first switch and no-match recovery.
- [x] Persist pseudonymous request and outcome events for authenticated students.
- [ ] Persist complete recommendation snapshots for replay if required.

Gate — demonstrate the PRD query offline from external providers and reproduce the worked totals and score.

## Phase 2 — Complete a decision (F06, F08, F09)

- [x] Compare verified IST mess windows and personal menu entries with final delivery quotes. Record a zero-spend local choice separately from plans.
- [x] Build versioned cart, coupon validation, quote refresh, idempotent checkout, simulated timeline and owner-only order ratings.
- [x] Add local weekly target, overage acknowledgement and spending history.
- [x] Back spending history with the authenticated ledger.

Gate — complete both decision paths on separate searches. Concurrent retries leave a single order and correct spend.

## Phase 3 — Personalization and groups (F07, F05)

- [x] Add account consent, bounded cuisine weights, dislikes, recommendation feedback, corrections, reset and delivered-order variety.
- [x] Add expiring invites, confirmations, private preferences and revision checks for browser-based demo sessions.
- [x] Implement individual meals, shared pricing, estimated savings, fair ranking, four-profile preview and no-consensus recovery.

Gate — verify opt-out and reset, then run a multi-session group journey with conflicting limits.

## Phase 4 — Analytics and hosted adapters (F10, F01)

- [x] Build campus-scoped report queries, independent date filters, charts and accessible tables.
- [x] Track recommendation, cart, checkout, feedback and group events. Separate generated scenarios from observed activity.
- [x] Implement multilingual Pydantic intent extraction, grounded Gemini evidence, offline fallback, assistant integration and mocked provider failure tests.
- [ ] Verify Gemini with authorized synthetic prompts and apply hosted access and quota controls.
- [x] Integrate Supabase email/password Auth with mocked exchange and invalid session checks.
- [ ] Verify sign-up, confirmation, expiry and logout against a live Supabase project.
- [x] Reconcile analytics with fixture decisions and check role isolation.

Gate — demo passes with providers disabled. Require separate credentialed smoke evidence before claiming hosted readiness.

## Phase 5 — Hackathon release

- [x] Run the automated [test plan](TEST_PLAN.md), production build, accessibility scan and mobile checks. See the [engineering audit](ENGINEERING_AUDIT.md).
- [ ] Validate assistive technology and additional browser engines on real devices.
- [x] Check fixture redaction, client build markers, disposable database rollback/reapply and repeatable seed.
- [x] Verify locked installation and production build from a clean checkout.
- [ ] Verify hosted CI on GitHub.
- [ ] Prepare a short demo script covering solo, mess, group and analyst journeys. Document known limits and rollback.

Gate — all ten criteria have evidence, no unresolved safety or authorization failures, and every simulated surface is labelled.

## Release follow-up

- [x] Include source, synthetic data, browser assets, migrations, tests, lockfiles and environment templates in Git.
- [x] Add opt-in provider checks, Firefox and WebKit selection, and the supported Starlette test transport.
- [ ] Verify live Gemini responses, hosted role isolation, login and persistence in authorized staging.
- [ ] Run Firefox and WebKit on a runner with Playwright browser downloads and complete physical-device checks.

- [x] Link assistant prompts to meal results, prioritize matches over incompatible mess entries and explain local fallback. Verified the spicy request at three Chromium viewport sizes.
- [x] Allow slower Gemini responses and report latency and safe HTTP diagnostics in the provider check.
- [x] Add isolated Gemini key prompt, handle multipart responses, and align assistant timeout limits.
- [x] Bound Gemini 503 retries and verify local budget and diet enforcement during provider cooldown.

## Public demo deployment

- [x] Build the guest-only Docker image and check health, simulated HTTPS origin, password blocking, catalogue, imagery and mobile simulated checkout locally.
- [ ] Verify the current free always-on allowance, deploy the root image to Northflank and check the public HTTPS URL after inactivity.

## FastAPI Cloud deployment

- [x] Configure the backend entry point, verify the upload file list and exercise the authenticated Next.js proxy locally.
- [x] Include the FastAPI CLI in production dependencies and verify startup, health and proxy access with a clean locked install without dev packages.
- [ ] Authenticate with FastAPI Cloud, check the available plan, deploy and verify guest checkout using the public Vercel origin.
- [ ] Move temporary account state into shared durable storage before scaling beyond one instance.

## Hackathon presentation

- [x] Capture the local demo, reproduce solo and group quotes, render and review both decks, and prepare scripts and judge answers in [presentation](../presentation/README.md).
- [ ] Fill in team and event details, collect campus evidence and verify the public guest journey before adding a demo QR code.
