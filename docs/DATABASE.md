# PostgreSQL and Supabase

## Implemented storage

Use the [local instructions](../README.md) or a dedicated Supabase demo project. The four ordered SQL migrations in supabase/migrations create the private wte schema. Keep it out of the Supabase Data API exposed schemas. No application table privileges are granted to anon, authenticated or PUBLIC. Never use the schema owner for API reads.

- The synthetic catalogue uses stable UUIDs and a single validated dataset in apps/api/app/catalogue. Every row has synthetic=true. The API defaults to CATALOGUE_PROVIDER=fixture. The postgres option requires a server-only DATABASE_URL for wte_reader. Invalid configuration or connection failure returns 503 without switching providers.
- The login role wte_reader can only select synthetic rows. Restrictive policies hide inactive restaurants, their coupons and dishes, zero stock and unverified mess entries. The API validates a consistent catalogue snapshot per request before filtering. This simple strategy targets 200 dishes. Introduce indexed queries and connection pooling before expanding to a production-scale dataset.
- Hosted account tables are schema foundations only. Login uses a separate server-side account store. The demo group service writes exclusively to group_sessions. The NOLOGIN role wte_student has owner-scoped reads. A future trusted session service must verify the subject, map it to the internal user UUID and set wte.student_id transaction-locally with parameterized set_config before switching roles. Never trust a client-supplied student ID or grant this role to a browser login. Missing identity returns no rows. Sessions, analyst grants and unprojected group data have no client access.
- Hosted subjects reference Supabase auth.users when present at migration time. Plain PostgreSQL enforces demo-only users. RLS cannot restrict a table owner or superuser, so keep migration credentials separate.

## Student accounts and simulated orders

FastAPI initializes a private SQLite file at `~/.whattoeat/accounts.db` or ACCOUNT_DB_PATH. The same store is used with Supabase identity. PostgreSQL remains optional for the catalogue and groups. The account store requires durable storage on one API host. Keep it out of source control and restrict filesystem permissions. Multi-host PostgreSQL account replication remains future work.

Students have a unique provider-scoped subject, revision and validated profile including cart. Local passwords use salted scrypt. Guest subjects are random. Sessions store a token digest, binding UUID, expiry and subject. Logout removes the session. Issuance and logout purge expired sessions and unreachable guest data. Registered records persist. Receipt rows reference the subject, with a unique subject and idempotency UUID pair, canonical request and server-generated bill. A SQLite immediate transaction serializes version checks, receipt creation and cart clearing. Weekly spending derives from receipts. Only the owner can rate an order.

## Account food memory and menu entries

The API validates the profile on every save. Entries are keyed by campus-specific weekly window UUID. A separate choice key combines the IST week and window UUID, so a prepaid choice creates no order or spending entry. One personal main per slot may be replaced or removed. The server never writes student entries to the shared weekly menu.

Memory stores consent time, explicit cuisine scores, up to 20 disliked ingredients and the latest 50 per-dish ratings. Only after opt-in do receipts include an optional dish list for learning. Turning off learning strips that list. Full memory reset clears manual taste preferences and ratings too. Receipt amounts, item descriptions and times remain in the ledger. Order ratings are distinct from taste feedback.

## Short-lived group sessions

The group demo uses its own group_sessions table, separate from the planned hosted account tables. Each row stores a UUID, unique invite digest, expiry, revision and a server-only document with hashed browser identities, individual confirmations and the current proposal. A conditional update checks revision and expiry atomically. Expired rows are inaccessible and removed on the next creation. Private requirements are stored as plain data on the server. Use synthetic inputs only.

Without GROUP_DATABASE_URL the API uses SQLite in a private directory. In Compose the group_state volume persists this file. A configured PostgreSQL connection must use wte_groups. The API fails closed on a connection error. Migration 20261221000400_group_sessions.sql grants that role access only to the isolated demo table. The API enforces membership and filters responses. The catalogue reader and student roles have no access.

For an existing PostgreSQL demo apply the new migration once as owner. Assign the service role a unique password with `\password wte_groups` in psql. Set GROUP_DATABASE_URL in the FastAPI environment only. For the local scripts set WTE_GROUP_PASSWORD in the ignored .env.db to the same random hex value. Fresh local setup provisions this automatically.

## Supabase setup and seed

Use a fresh dedicated project with permission to create roles. Install the Supabase CLI and psql. Use an authenticated CLI session. From the repository root, set SUPABASE_PROJECT_REF to the target project reference. Review the dry run before applying. Run the following against the intended demo project only.

```sh
test -f supabase/config.toml || supabase init
supabase link --project-ref "$SUPABASE_PROJECT_REF"
supabase db push --dry-run
supabase db push
```

Alternatively apply each migration once in filename order with psql using the direct owner connection and ON_ERROR_STOP. Do not apply both methods. The local bootstrap only initializes a fresh schema. For later changes apply new migrations individually.

Use a secure server environment to supply PGHOST, PGDATABASE, PGUSER and PGSSLMODE=verify-full with PGSSLROOTCERT pointing to the trusted Supabase CA. Use the direct endpoint or session pooler. As migration owner, run `psql -W` and at its prompt run `\password wte_reader` to assign a unique random password. Exit with `\q`.

Supply MIGRATION_DATABASE_URL only in a seed shell using the owner connection string with verified TLS. Percent-encode special characters in passwords. From the repository root run

```sh
uv sync --project apps/api --locked
uv run --directory apps/api python -m app.catalogue.store
unset MIGRATION_DATABASE_URL
```

In a separate API environment set DATABASE_URL to the verified TLS URI for wte_reader. Use the pooler-specific username if applicable. Start with `CATALOGUE_PROVIDER=postgres pnpm api`. Check GET /v1/health/ready and GET /v1/campuses. No Supabase service key or frontend credentials are needed.

## Dataset and recovery

For existing installations apply 20261221000300_recommendations.sql once before reseeding. It adds platform_paise to pricing_rules and nullable rating_tenths to restaurants. The demo-v2 fixture uses a 300 paise fee and illustrative ratings from 39 to 47 tenths.

The synthetic.txt menu contains ten distinct entries per fictional restaurant. Fixture code adds estimated delivery, weight-based portions, packaging, two fixed coupons per restaurant and 63 recurring windows with 126 entries. Nutrition is illustrative per serving. Unknown allergen coverage is null and must never be interpreted as allergy-safe. Coupon validity spans 2025-01-01 through the exclusive 2036-01-01 UTC boundary. Reseeding refreshes fixture fields including inventory but preserves private rows and unrelated IDs.

Run `sh scripts/test-db.sh` for a disposable PostgreSQL 17 database. It exercises both standalone mode and a simulated auth.users table, validates schema and row isolation, and runs rollback and reapply in a transaction. The SQL files in supabase/rollback drop data. Use group_sessions.sql, recommendations.sql, private.sql then catalogue.sql only on disposable databases. For a shared project take a backup and use a reviewed forward migration.

## Design conventions

Use UUID primary keys, timestamptz instants and nonnegative bigint paise for stored amounts. All intervals are start-inclusive and end-exclusive. Use Asia/Kolkata for campus dates and Monday 00:00 week boundaries. PostgreSQL is the authoritative ledger.

## Relations

The tables below support the planned workflows. IDs referencing another entity are foreign keys. Use composite references for campus and owner consistency.

| Tables | Contents and invariants |
|---|---|
| campuses, users, analyst_grants | Campus name and timezone. Unique auth subject and mode, campus, diet, exclusions, nullable weekly target, memory enabled and learning boundary. Unique analyst and campus pair. |
| web_sessions, demo_sessions | Hashed opaque identifiers, expiry and revocation. Encrypt hosted token material in the server session store. Separate database privileges for proxy and API. |
| restaurants, dishes, coupons | Restaurant campus, delivery fee and active state. Dish restaurant, name, cuisine, tags, diet, portion, allergen coverage, price, packaging, ETA, stock and version. Coupon restaurant, validity, threshold and discount. |
| mess_windows, mess_items | Campus and non-overlapping time range per meal service. Items reference a window with diet, allergens, verified and included flags. |
| decisions, decision_matches | Student, campus, creation time, confirmed filters, result count, engine version, outcome and outcome time. Unique decision and dish with ranked quote snapshot. Optional chosen mess item. |
| memory_overrides | Unique user and cuisine with numeric weight constrained to [0,1]. Compute learned weights from eligible orders on read. |
| groups, group_members, proposals | Host, campus, unique invite digest, expiry and revision. Unique group and user plus unique join position, filters and confirmation. Planned hosted storage needs per-member dish assignments before it can replace group_sessions. |
| carts, cart_lines | One cart per student, version, decision, quote snapshot and expiry. Unique cart and dish with positive quantity. |
| orders, order_lines | Unique decision and unique (student, idempotency key), request digest, campus, placed time, simulated delivery time, immutable totals and policy version. Lines snapshot dish ID, name, cuisine, quantity and unit price. |

Validate snapshot JSON against versioned schemas. Check totals against the engine equation. Index restaurants by campus and active state, dishes by restaurant and stock, orders by student and placed time, decisions by campus and creation time, and sessions and groups by expiry.

## Planned transaction services

- On cart replacement lock the owner cart and compare versions. Validate decision ownership and open state, enforce a single restaurant, recompute and increment version. Never trust cached client totals.
- Checkout locks the student, checks prior key, then locks decision, cart and catalogue rows in stable order. Recompute at server time, including weekly spend and available stock. Compare economic fields and expiry. Require fresh consent for changed terms or weekly overage. On failure create no order. On success decrement stock, insert order and lines, close decision and clear cart in one commit. A concurrent mess choice locks the same decision and cannot become a second outcome.
- Count placed orders once toward spend, including pending deliveries. No target means remaining is null. Derive simulated states from placement, halfway to delivery and delivery time (confirmed, on the way, delivered). Only delivered orders feed memory.
- Serialize group changes on the group row. Reject excess members or expired invites. Increment revision and invalidate any proposal on edits. Recheck current member restrictions before returning a proposal.

## Protection and lifecycle

Use migrations under a separate owner. Deny direct browser table access, enable row-level security on exposed schemas and scope repository queries by verified identity. Limit analyst access to aggregate projections. Never persist raw assistant prompts. Purge expired sessions and group preferences, and clear demo data only in isolated demo databases. Define hosted retention and deletion policies before a real pilot.

Seed stable synthetic IDs, weekly menus and fixed coupon periods with transactional upserts. Reapplying seeds must preserve student-created rows. Test forward migration, seed twice, rollback and restore on a disposable database.

## Prototype event store

The API initializes reporting_ids, cart_links and product_events in ACCOUNT_DB_PATH. reporting_ids maps a subject to a random UUID. Cart attribution is scoped by that UUID and cleared at checkout or removal of the tracked dish. Event rows contain campus, pseudonymous actor, event type, decision or group reference, server milliseconds, numeric value, constrained label and deduplication key. The campus/time index supports report queries. Raw prompts, emails, names, diets, invite codes and credentials are excluded.

Guest cleanup drops the identity mapping and cart link. Pseudonymous events persist for reporting. Generated scenarios never enter the database. Group events are best-effort after successful group writes. The store is for a single-host prototype. Define retention, consent, small-cohort suppression and rate limits before a real campus pilot.

## Issued checkout quotes

FastAPI creates issued_quotes alongside the SQLite account tables on first use. The latest quote JSON and account version are keyed by session digest, with cascading deletion when the session is removed. The ledger checks idempotency first, then verifies the issued snapshot and current server prices before any new receipt. Existing sessions need to refresh older quotes once. The additive table can remain unused during application rollback.

For a fresh local schema, scripts/local-db.sh now adds a missing group role password to a legacy two-key .env.db. Existing PostgreSQL schemas still require the explicit group migration and matching credentials described above.
