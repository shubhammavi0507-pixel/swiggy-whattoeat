# Architecture

Proposed modular monorepo. One transactional backend keeps the hackathon deployment small and lets recommendations and checkout share the same pricing rules.

## Ownership and layout

| Planned path | Responsibilities |
|---|---|
| apps/web/app | Next.js App Router pages for discovery, group, mess, cart, receipt, memory, budget and analyst reports. Server-only route handlers proxy a fixed allowlist of API paths. |
| apps/web/features | Strict TypeScript feature components. Tailwind CSS and shadcn/ui primitives, Recharts for reports. Local draft filters and pending states only. |
| apps/api/app/api | FastAPI routers, Pydantic request and response validation, session dependencies, rate limits and error translation. |
| apps/api/app/accounts | Password exchange, local and guest identity, private profile, simulated checkout and feedback. |
| apps/api/app/groups | Demo membership and revision checks, private responses, group optimization, SQLite and PostgreSQL persistence. |
| apps/web/lib/memory.ts | Filter completed demo receipts by consent, derive bounded cuisine weights, retain explicit feedback and recent dish IDs. |
| apps/api/app/recommendations | Stateless search and refinement, compatibility checks, combination enumeration, scoring and ranking. All prices use catalogue/pricing.py. memory.py adjusts only soft preference points. mess.py compares the service window to the returned ranked options. |
| apps/api/app/domain | Pure Python eligibility, pricing, scoring, consensus, memory and week boundaries. Inject clock and policy version. |
| apps/api/app/services | Use cases, transaction boundaries, authorization and provider interfaces. |
| apps/api/app/adapters | PostgreSQL repositories, Supabase token verification. |
| apps/api/app/intent | Pydantic contracts, deterministic multilingual parser, Gemini provider and evidence validation. |
| supabase/migrations and apps/api/app/catalogue | Ordered SQL migrations, repeatable synthetic fixtures, PostgreSQL access and browse routes. |
| packages/contracts | Generated TypeScript types and reviewed OpenAPI snapshot. No private configuration. |
| tests/e2e | Playwright journeys against isolated demo data. |

## Request flow

1. Browser sends same-origin requests with an opaque HttpOnly, Secure on HTTPS, SameSite=Strict session cookie. Next.js server validates origin and custom request header on mutations, strips caller identity headers and forwards the server-held bearer token over TLS. Disable shared caching of private responses.
2. FastAPI verifies the token, loads current roles and campus scope, validates strict schemas and authorizes the resource. Return 404 for inaccessible private identifiers. Never accept caller-supplied owner IDs.
3. Interpret free text into editable constraints. After confirmation, query campus data, filter, price and score in Python. Render returned structured facts. Gemini has no database access or tools.
4. Reprice the cart on writes and at checkout. Commit receipt and cart clearing atomically. The web client derives simulated delivery progress from server receipt time and ETA. No background worker required.
5. Aggregate scoped event rows in FastAPI from the private SQLite account store. Generate synthetic scenarios independently in memory. Keep raw private rows out of the analyst interface.

## Identity and configuration

- Local mode uses isolated guest sessions or registered demo accounts. FastAPI hashes random bearer tokens and scopes reads to the resolved subject. Writes also check the session binding. Login changes notify other tabs. Logout revokes the application session. Personal screens remain gated until the account loads. Observed reports require server-side ANALYTICS_GRANTS. Generated fixtures remain available to signed-in demo users.
- With SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY, FastAPI calls Supabase Auth signup or password grant and verifies the returned access token via /auth/v1/user. It discards provider tokens after exchange. The application session is capped at the provider lifetime or one hour, whichever is shorter. No automatic refresh or provider logout propagation is implemented. A provider outage never switches to local credentials.
- See [startup and storage](../README.md) for settings. Keep provider keys and database credentials out of NEXT_PUBLIC_ variables.

## Reliability and observability

Expose liveness and database/schema readiness separately. Bound request sizes, throttle sessions, join attempts and model calls. Use request IDs and structured latency, fallback and error counters. Redact prompts, health preferences, invite codes, cookies and credentials. If Gemini fails, use local parsing. If the database fails, return a retryable error and preserve drafts. Never invent cached prices. See [API contracts](API_SPEC.md) and [transaction rules](DATABASE.md).
