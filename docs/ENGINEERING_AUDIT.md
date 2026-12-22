# Engineering audit · 22 December 2026

**Ready for a local synthetic demo. Public release remains blocked.** The initial audit found only LICENSE tracked. The release follow-up versioned the application and verified a frozen install and production build from a clean local clone. No live payment, delivery or production provider operation was performed.

## Verification

Node 24.22.3, Python 3.12.14, PostgreSQL 17 and Chromium 156 on Linux. The review covered the web routes and controls, API domains, contracts, fixtures, persistence, SQL roles and migrations, configuration, CI, startup scripts and tests.

| Check | Final result |
| --- | --- |
| `pnpm contracts` | OpenAPI and TypeScript outputs matched prior checksums |
| `pnpm lint` and `pnpm format:check` | ESLint, Ruff and Prettier passed |
| `pnpm typecheck` | Web and test TypeScript plus strict mypy passed |
| `pnpm test` | 144 Python unit and integration cases passed, 3 database cases skipped here. All 11 Vitest cases passed |
| `sh scripts/test-db.sh` | All 3 deferred cases passed against disposable PostgreSQL, including role boundaries and migration checks |
| `CHROMIUM_PATH=/usr/bin/chromium pnpm e2e` | 54 passed across phone, tablet and desktop projects |
| `pnpm build` | Production build compiled and generated 21 static pages |
| `docker compose config --quiet` and shell syntax checks | Passed |

Total of 212 passing executions across the suites, counting each browser project separately. No remaining test failures. The original Starlette TestClient warning was resolved during release follow-up with a development-only httpx2 dependency. Production provider clients still use httpx. No failing tests were removed.

## Findings and changes

Four regression cases initially failed for modified checkout data, egg exclusions and plant-based requests. All passed after fixes.

- **Checkout and account isolation.** A client could revise a quote's expiry while it was still valid. New orders require the latest exact session-bound quote, current account version and fresh server pricing. Tests cover ownership, stale writes, concurrent retries and revocation. For example, shortening an issued expiry by 30 seconds now gives 409. A string where integer paise are required gives 422. A retry of a completed request with its original key and body returns the original receipt. A second tab requesting a new bill can invalidate the first tab's quote.
- **Intent and hard limits.** Eggless now excludes egg and plant-based maps to vegan. Instruction detection normalizes whitespace and case. The provider extracts structured preferences only. Catalogue, prices and permissions stay server-controlled. Tests exercise malformed responses, fallback and instruction handling. Natural-language coverage is finite. Unknown allergy safety blocks matches for recognized allergies. Synthetic ingredient data cannot establish medical safety.
- **Pricing and ranking.** Independent decimal arithmetic reconciled 200 singles and 1,100 two-serving baskets across all 20 fixture restaurants, including duplicate servings. Under demo-v2, a ₹130 subtotal earns ₹20 off, leaving ₹110 plus ₹5.50 tax, ₹3 platform fee, packaging and delivery. All returned matches across 54 campus, diet and budget combinations respected the cap, local availability, diet and 30-minute limit. Group tests cover shared fees, individual caps, unavailable options and fairness against exhaustive search on a small menu. The evidence applies to the tested candidate space.
- **Navigation and feedback.** Unknown sections now return 404. Added progress feedback for coupons, onboarding and sign-out, prevented overlapping assistant input while parsing and bounded the intent request wait. Playwright checks keyboard focus restoration and narrow cart controls.
- **Accessibility and layout.** Fixed orange text contrast, mismatched mess edit labels, hidden focusable charts and cart overflow at 320 px. A one-off axe-core 4.14.1 scan at 360 px found no remaining tagged WCAG A/AA violations on the signed-out screen and 15 signed-in routes. Width checks at 320, 360, 820 and 1366 px found no horizontal page overflow. The scan covered home, discover, assistant, group, mess, budget, recommendations, memory, profile, analytics, orders, login, cart, checkout and receipt. This sample excludes some interaction states and cannot certify accessibility.
- **Database and configuration.** Fresh local schema setup now fills a missing group role password in a legacy two-password file. A shell simulation verified repeat runs preserve the generated value. Existing schemas require the [documented migration](DATABASE.md). PostgreSQL tests used local roles and simulated auth records. Browser tests isolate their data and provider settings. Inert build markers and server credential names were absent from browser static assets. Local credentials stayed ignored.

## Production readiness

- [x] Exercise credential-free demo journeys, simulated checkout, feedback, analytics and group flow.
- [x] Exercise configured Gemini and Supabase paths with mocked HTTP and inert keys. Verify PostgreSQL permissions, rollback and reseeding locally.
- [x] Review and version the intended application, lockfiles, migrations, tests and CI with secrets excluded. Verify frozen installation and build in a fresh checkout.
- [ ] Confirm the remote GitHub Actions result.
- [ ] Run authorized staging checks with real Gemini and Supabase credentials, including email confirmation, session expiry and revocation, rate limits and fallback. Live credentials were unavailable. Check hosted RLS with real identities.
- [ ] Require HTTPS, configure WEB_ORIGIN, restrict API access and set demo abuse limits and provider quotas.
- [ ] Protect and back up the single-host SQLite account and event stores, or migrate before scaling out. Test restoration and define retention for preferences and analytics.
- [ ] Check keyboard and screen-reader journeys on physical devices and additional browser engines. Exercise load, monitoring, rollback and dependency upgrades including TestClient.

See the [test plan](TEST_PLAN.md) for repeatable coverage and the [roadmap](ROADMAP.md) for release sequencing.


## Release follow-up

The original 212 executions above predate two additional provider smoke-check tests. The new tests use controlled responses to verify that the Gemini smoke check rejects fallback and that the Supabase smoke check rejects fixture mode and disabled email login. See the [configuration instructions](../README.md#architecture-and-release-configuration) before running against a real project. No staging credentials were found. Playwright Firefox and WebKit downloads returned HTTP 403 in the audit environment. Test discovery worked for both engines.
