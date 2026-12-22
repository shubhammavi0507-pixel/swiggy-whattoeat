# Verification plan

**Foundation checks** cover liveness, API errors, client validation, responsive navigation and outage recovery. See [verification commands](../README.md). The matrix below describes the full release targets. Current tests exercise a subset in demo mode. Test IDs correspond to [PRD acceptance criteria](PRD.md). Use a frozen clock, isolated PostgreSQL and labelled synthetic fixtures. Treat all cross-user access, incorrect totals and dietary constraint violations as release blockers.

## Catalogue checks

Run `pnpm test` for fixture validation, exact menu and weekly slot counts, price and tax boundaries, coupon expiry and ties, campus scoping, filtering and provider failures. The three PostgreSQL cases skip without TEST_DATABASE_URL. Run `sh scripts/test-db.sh` to supply a fresh cluster automatically. It verifies repeated seeding, row parity, RLS, denied writes, private ownership, foreign keys, rollback and reapply. A simulated auth table does not verify live Supabase connectivity.

## Student demo

Run `pnpm build` followed by `pnpm e2e`. Chromium runs at 360×800, 820×1100 and 1366×900. The suite covers the catalogue bridge, retry states, meal requests, match explanations, cart caps, simulated purchase and budget history, date filtering, navigation, profile edits, saved meals, group proposals and mess plans. Playwright also checks ambiguous group scope and Hindi allergy blocking. Vitest checks intent merging, paise splitting, local data validation and week boundaries. Pytest checks multilingual extraction, redaction, evidence rejection, timeouts, 429 cooldowns, malformed responses, basket totals, group shares, invalid lines and incompatible diets. Hosted services and multi-user permissions remain separate release gates.

## Acceptance matrix

| ID | Test and expected outcome | Primary tools |
|---|---|---|
| F01 | Parse “₹150 tak, veg, 25 min” and “under ₹150” to 15000 and 14999 respectively. Conflicting diets prompt clarification. Timeout, injected instructions, unknown allergen and fabricated price fields cannot create a result. Verify editable confirmation with providers off. | Pytest, Playwright |
| F02 | Mix inactive, wrong-campus, incompatible, missing allergen coverage, late and expensive dishes with six valid ones. Only the top three valid meals return. Swap mood and hunger, check expected rank changes, then force zero results and recover. | Pytest, Playwright |
| F03 | Assert 12800 versus 14900 paise in the worked case. Check exact cap and one paise below, coupon ties, expiry, minimum spend, tax half-paise rounding, quantity changes and cheapest-first ordering. Verify combo totals against cart quotes and exercise refinement and surprise at mobile, tablet and desktop widths. | Pytest, Vitest |
| F04 | Expect 72 in the worked example. Check bounds and displayed sum for generated inputs. Shuffle equal candidates and assert stable ID ordering. Expand explanation using keyboard. | Pytest, Vitest |
| F05 | Split each shared charge in join order. Verify personal totals sum to the canonical basket and compare savings to separate quotes. Check the optimizer against exhaustive enumeration, unknown allergens, insufficient stock, inactive restaurants, missing budgets and mixed diets. Reject a share above cap. Prefer scores [70,70] over [60,95]. Test expired codes, seventh entrant, pending confirmations, edited revision, incompatible diets and hidden shares. | Pytest, Playwright |
| F06 | At window start show a verified compatible included lunch with additional spending equal to the first eligible final quote. At end show unknown availability. Missing or incompatible entries cannot yield savings. Choosing mess leaves spending unchanged. | Pytest, Playwright |
| F07 | Confirm opt-out gives neutral weight. With consent and two delivered same-cuisine orders expect 0.75. Pending orders do not count. Override, reset and verify neutral ranking and unchanged spend. | Pytest, Playwright |
| F08 | Exercise add, edit, remove, mixed restaurant, expired quote, stock loss and double-click. Race two identical keys, different payloads and a mess choice. Assert one terminal outcome, no partial writes and correct receipt timeline after clock advance. | Pytest, Playwright |
| F09 | Set ₹500, spend ₹450 then request ₹125. Require acknowledgement and show ₹75 overage after purchase. Cross Monday midnight India time and expect zero new-week spend. Retain previous receipts. | Pytest, Vitest, Playwright |
| F10 | Reconcile the business model fixture, date boundaries, blank interval, chart and table. Student access returns 403. Analyst cannot query another campus or retrieve individual records. | Pytest, Vitest, Playwright |

## Execution gates

1. On each change run Python unit and database integration tests, TypeScript type checking, Vitest component tests and the OpenAPI compatibility check. Validate malformed JSON, unknown fields, invalid UUIDs, overlong text and out-of-range quantities. Verify migrations and seed idempotence.
2. Run Playwright against a production web build and real demo API with external provider traffic blocked. Use separate browser contexts for identities. Check 360 px and desktop widths, keyboard focus, contrast, status announcements, retries, empty states, refresh and back navigation. Exercise every essential action.
3. Test CSRF, expired and forged sessions, owner-ID substitution, analyst scope, rate limits and missing configuration. Scan built client assets, logs and response bodies for seeded secret canaries. Force database outage and transaction rollback.
4. Before hosted use, separately test Supabase login, logout and refresh plus Gemini schema compliance with authorized test accounts and synthetic prompts. Mark unavailable provider checks as unrun.
5. Record commit, fixture version, commands, environment, pass/fail/skip counts and redacted traces. Fail CI on zero collected tests. Repeat fixed-input ranking and concurrent checkout checks before release.

## Mess and memory verification

Run `uv run --project apps/api pytest apps/api/tests/test_mess_memory.py`, `pnpm exec vitest run apps/web/lib/memory.test.ts` and, after a build, `pnpm e2e tests/e2e/memory.spec.ts`. Exercise IST boundaries, missing mains, allergy restrictions, no affordable delivery, meal edits, preference score bounds, manual overrides, consent, delivery completion, repeat avoidance and ledger-preserving reset.

## Group verification

Run `uv run --project apps/api pytest apps/api/tests/test_groups.py` for deterministic optimization, isolation and conflict cases. Run `sh scripts/test-db.sh` to verify the group service role and stale writes against disposable PostgreSQL. After `pnpm build`, run `pnpm e2e tests/e2e/groups.spec.ts` to exercise separate host and guest contexts, one private breakdown per browser, reload, group totals and a revised ₹1 budget on each viewport.

## Accounts and simulated orders

Run `uv run --project apps/api pytest apps/api/tests/test_accounts.py` for identity isolation, revoked and expired sessions, mocked Supabase exchange, stale writes, forged prices, stock changes, dietary rejection, budget enforcement, owner-only feedback and four concurrent checkout retries. Each test gets a temporary account store.

After `pnpm build`, run `pnpm e2e accounts` for registration, protected pages, onboarding, session changes, cart persistence, coupon validation, removal, simulated order and rating persistence. Playwright disables hosted login and uses a separate account file. Verify live Supabase email confirmation and login separately before deployment.

## Analytics verification

Run `uv run --project apps/api pytest apps/api/tests/test_analytics.py` to reconcile the four-decision fixture, IST boundaries, later group outcomes, access controls, source separation, deduplication and rating edits. Run `pnpm build` and `pnpm e2e analytics` to check dashboard controls, chart rendering, date validation, campus independence, protected observed reports and stable decision IDs across re-sorts. For an authorized smoke test, use the [grant instructions](../README.md) with a fresh account database. One selected request, one simulated order and a five-star review should give one conversion and 5/5 satisfaction.

## Engineering audit regressions

Run `uv run --project apps/api pytest apps/api/tests/test_audit.py` to independently price 1,300 single and two-serving baskets under the published demo-v2 policy and check 54 campus/diet/cap cases. Account tests cover altered expiry times, monetary type coercion and unknown quote fields. Intent tests cover egg exclusions, plant-based requests, multilingual content, whitespace-normalized instruction detection and an HTTP flow with a mocked configured Gemini provider. Playwright shell tests check unlisted sections, keyboard focus restoration and cart controls at 320 px. See the [engineering audit](ENGINEERING_AUDIT.md) for evidence and remaining release checks.
