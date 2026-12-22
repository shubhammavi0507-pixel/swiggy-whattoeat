# WhatToEat

Independent hackathon prototype for Indian college students. No official Swiggy affiliation. The student demo combines a responsive Next.js interface and a FastAPI catalogue backed by synthetic fixtures or PostgreSQL. No real ordering, payments, hosted authentication or live AI calls are enabled by default.

## Start locally

Use Node 24.22.3, Python 3.12, pnpm 11.25.0 and uv 0.13.9. With Node and Python installed, run these commands from the repository root in a POSIX shell. Skip the first two if the tools are already installed.

```sh
npm install -g pnpm@11.25.0
python3.12 -m pip install --user uv==0.13.9
export PATH="$(python3.12 -m site --user-base)/bin:$PATH"
pnpm install --frozen-lockfile
uv sync --project apps/api --locked
pnpm dev
```

Open http://localhost:3000 and look for “API connected” in the footer. Stop both processes with Ctrl+C. Alternatively run `pnpm api` and `pnpm web` in separate terminals. No env file or provider credentials are required. For a custom backend origin copy apps/web/.env.example to apps/web/.env.local, edit API_BASE_URL and restart Next.js. Keep this variable server-side.

```sh
curl -fsS http://127.0.0.1:8000/v1/health/live
curl -fsS http://localhost:3000/api/health
```

Both should return data.status equal to ok and unique request IDs. The web server proxies liveness and a fixed set of catalogue and demo operations. A timeout or invalid upstream response returns 503. Restart the API and select Retry in the footer. The API process check does not imply database readiness.

## Student accounts and checkout

After `pnpm dev`, open http://localhost:3000. Choose **Try a private demo** to get a new guest profile for up to 24 hours. For a reusable local account, choose **Create account**, use a fictional email and unique test password, then set your name, campus, diet and weekly target. Profile includes Sign out. Guest access ends on sign-out. Registered students can sign back in from another browser connected to this API.

Add a Bengaluru Masala Dosa and open Cart. The automatic offer selects CAMPUS10 at ₹85. HOSTEL20 requires at least ₹130 in food. Try increasing the quantity to two, applying a code and reviewing the final bill. Quantity changes reset the manual coupon to automatic. Checkout and delivery are simulated. No payment details are requested. Rate the order from the receipt or /orders.

For Supabase email/password login, enable email authentication in a dedicated project. Export `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in the FastAPI environment before starting `pnpm api`. Run `pnpm web` in a separate terminal. The legacy `SUPABASE_ANON_KEY` also works. Never use a service-role key. If email confirmation is enabled, confirm then sign in. The API verifies identity with Supabase and issues its own session lasting at most one hour. Sign in again after expiry. Partial configuration blocks authentication. Guest access and local passwords are disabled in hosted mode.

Account data uses a private API-side SQLite file in both modes. Set `ACCOUNT_DB_PATH` to a durable private location if needed. Docker Compose mounts /state. Use one API host, HTTPS and an explicit `WEB_ORIGIN` on Next.js behind a reverse proxy. Keep the API private. The credential-free demo is for local development. See [storage limits](docs/DATABASE.md).

## Food intent

With the API running, try the credential-free parser directly.

```sh
curl -fsS http://127.0.0.1:8000/v1/intent -H 'Content-Type: application/json' \
  -d '{"text":"Mere paas 100 rupaye hain, spicy veg khana chahiye."}'
```

For optional Gemini extraction, supply `GEMINI_API_KEY` from your secret manager to the API shell only. Start it with `INTENT_PROVIDER=gemini GEMINI_MODEL=gemini-3.1-flash-lite pnpm api`. Run `pnpm web` in a separate shell without that secret. Restart FastAPI to change providers. Never use a public environment variable or commit a key. The API can send redacted request text to Google when enabled. Use synthetic prompts and keep personal details out of requests. Leave the provider local on public demos until access and quota controls are deployed.

See [intent behavior](docs/AI_ENGINE.md) and [API fields](docs/API_SPEC.md). Run `uv run --project apps/api pytest apps/api/tests/test_intent.py` for offline parser and transport tests.

## Recommendations

Run `pnpm dev` and visit /assistant. Try “Idli and dosa under ₹200”, switch to Combos or Single dishes, and expand Why this match? for exact points and fees. Cheapest first reorders all eligible options by final price. Favor different dishes uses the visible shortlist for variety. Surprise me selects one of the best three. The assistant uses derived memory signals only.

The [recommendation endpoints](docs/API_SPEC.md) accept structured preferences or plain text. [Scoring rules](docs/AI_ENGINE.md) explain how to configure MATCH_WEIGHTS in the API environment. Restart the API after changing weights. Fixture users need no setup. Existing PostgreSQL users should apply [the new migration](supabase/migrations/20261221000300_recommendations.sql) once as owner and reseed using the [database instructions](docs/DATABASE.md) before starting this version.

## Try the student demo

- On the homepage, choose a campus and ask “Veg dosa under ₹150 in 25 minutes”. The assistant uses FastAPI for English, Hindi and Hinglish requests. Check the extracted chips, expand a match explanation or try Surprise me. Remove a cap before increasing it in a follow-up.
- Discover filters the selected campus by dish, restaurant, cuisine, diet and final price. Trending order is a curated demo list. The 32 generated food illustrations are representative category images shared across dishes. Check the written dietary labels. Allergy safety is unknown.
- Save a dish with the heart. Use the avatar menu to change your name and diet, set a weekly budget or see order history. Adding a dish from another restaurant or switching campuses prompts before clearing the cart.
- Group supports separate student sessions and an editable four-student demo. Mess shows the synthetic weekly menu and lets you mark a plan. Checkout verifies an updated quote, then adds a simulated receipt to the weekly spend. Analytics opens the synthetic report by default.
- The API scopes profile, favourites, mess plans, cart, target and simulated receipts to your session identity. Legacy browser-only profiles are ignored because they have no verified owner. Sign out before sharing a browser.

## Present the analytics dashboard

Run `pnpm dev`, sign in or choose **Try a private demo**, then visit http://localhost:3000/analytics. Use **Synthetic demo** for a repeatable 30-day scenario. Switch report campuses and select 7 or 30 days, or enter an inclusive IST interval up to 90 days. These filters leave the student’s campus and cart alone. **Refresh** requests an updated snapshot.

**Observed prototype** shows only actual interactions recorded by this API since event tracking was added. It requires a server-side grant. Register a local test account or sign in with Supabase, open /profile and expand **Analyst access ID**. As the API administrator, find the desired campus UUID with `curl -fsS http://127.0.0.1:8000/v1/campuses`. Stop the development processes, substitute both UUIDs below, then restart with the same account database.

```sh
export ANALYTICS_GRANTS='{"<analyst-access-uuid>":["<campus-uuid>"]}'
pnpm dev
```

Reload the app, request a recommendation, add a result, simulate checkout and submit a rating. Inspect **Observed prototype** for that campus. To revoke privileges, remove the grant and restart the API. A grant allows reading aggregate results only. See [metric definitions and attribution](docs/BUSINESS_MODEL.md). Use fictional data for the presentation. No business uplift or live sales are measured.

## Mess and food memory

With `pnpm dev` running, open /mess. Today is selected in IST. Pick a day and meal to compare the prepaid main with affordable delivery quotes. The editable delivery cap starts at ₹150. Enter menu saves a personal replacement for that recurring campus slot. Confirm the menu and prepaid coverage separately. Delete the entry to restore the campus menu. Plan this meal saves a reminder. Choose mess records a ₹0 decision only during a matching service window.

Open /memory from Profile to favourite cuisines, change their weights, add disliked ingredients, review feedback or opt into learning. Rate individual suggestions with Like or Less often. Orders placed before consent and orders still being delivered do not train memory. Turning learning off removes learned dish data. Clear food memory also deletes explicit scores, dislikes and feedback. Manage explicit diet separately in /profile, where All diets clears the restriction. These actions preserve receipts and saved dishes.

Menu edits and memory belong to your account and leave the campus menu unchanged. Searches send derived scores, ingredient dislikes, dish identifiers, feedback and the relevant menu entry to FastAPI. The Gemini adapter only receives redacted intent text. Use fictional inputs on shared devices.

## Group consensus

Run `pnpm dev` and open /group. Choose Create group, copy the 30-minute code before refreshing and share it with friends. Each participant opens the same campus in a separate browser profile or device, enters a display name and joins by code. Everyone confirms their own final spending cap and requirements. The host chooses Find group pick. Open Share for the personal fee breakdown. Changes invalidate the proposal. Close on this device clears the local shortcut only. Sessions and invitations expire together.

For a one-screen demo, edit the four synthetic students and select Find group pick. Try ₹1 for one budget to see a conflict. Private sessions show the caller’s own breakdown. The public demo preview only calculates data entered on that screen.

Fixture mode uses a local SQLite file under ~/.whattoeat. Set GROUP_DB_PATH for another private writable location. New local PostgreSQL setups provision a separate service role. See [database setup](docs/DATABASE.md) before upgrading existing installations. For deployment behind a reverse proxy, configure WEB_ORIGIN on Next.js to the exact public origin.

## Browse synthetic data

The default API uses local fixtures. For a persistent local PostgreSQL database, stop any existing API process and run the following from the root after installing dependencies. Docker Compose v2 and OpenSSL are required.

```sh
sh scripts/local-db.sh
sh scripts/local-api.sh
```

In another terminal run `pnpm web` if needed. Browse the catalogue through FastAPI's interactive docs or these requests.

```sh
curl -fsS http://127.0.0.1:8000/v1/health/ready
curl -fsS http://127.0.0.1:8000/v1/campuses
campus=548b8a2d-54e6-5d3a-9a71-6e2014950e50
curl -fsS "http://127.0.0.1:8000/v1/restaurants?campus_id=$campus"
curl -fsS "http://127.0.0.1:8000/v1/foods?campus_id=$campus&diet=vegetarian&budget_paise=12000"
curl -fsS "http://127.0.0.1:8000/v1/mess/menu?campus_id=$campus&weekday=1"
```

The local setup creates an ignored .env.db with random passwords, starts PostgreSQL on loopback port 55432, initializes an empty schema and seeds it. Keep that file private and paired with the Compose volume. Rerun `sh scripts/local-db.sh` to refresh seeded records. Stop with Ctrl+C and `docker compose stop db`. See [database setup](docs/DATABASE.md) for Supabase, roles, migrations and rollback.

## Structure

- apps/web/app holds the App Router shell and error boundaries. The all-pages dialog lists every preview from apps/web/lib/sections.ts. The shared Button follows the shadcn/ui composition pattern with Radix Slot and Tailwind.
- apps/api/app contains the FastAPI application, exception handlers and health router. Interactive schema lives at http://127.0.0.1:8000/docs during development.
- packages/contracts contains the OpenAPI snapshot and generated TypeScript definitions. Run `pnpm contracts` after API changes and review both outputs.
- tests/e2e exercises the production server, mobile navigation and retry behavior. See the [test plan](docs/TEST_PLAN.md) and [roadmap](docs/ROADMAP.md) for future scope.

## Verify

```sh
pnpm lint
pnpm format:check
pnpm typecheck
pnpm test
sh scripts/test-db.sh
pnpm build
pnpm exec playwright install chromium
pnpm e2e
```

Use `pnpm format` to apply formatting. Playwright starts its own API and production web server on ports 8100 and 3100. Rebuild after source changes. With Chromium already installed, skip the browser download and run `CHROMIUM_PATH=/usr/bin/chromium pnpm e2e`. To run the production web build manually use `pnpm --filter web start` alongside `pnpm api` with the development web server stopped.

## Optional API container

Use Docker Compose v2 instead of the local Python process. Leave port 8000 free and run from the repository root.

```sh
docker compose up -d --build --wait
pnpm web
```

Stop the web process with Ctrl+C and run `docker compose down`. The frontend stays local for hot reload. On networks with a private CA, BuildKit can temporarily mount a trusted Linux host CA bundle for dependency installation.

```sh
docker build --secret id=ca_bundle,src=/etc/ssl/certs/ca-certificates.crt -t swiggy-whattoeat-api apps/api
docker compose up -d --no-build --wait
```

## Architecture and release configuration

The Next.js server forwards allowlisted operations to FastAPI and stores session identifiers in HttpOnly cookies. FastAPI validates requests, calculates final prices in paise and ranks single dishes or combinations. Gemini can extract evidenced preferences only. The app includes campus mess comparison, opt-in food memory, student spending, two-to-six-person group decisions and a Recharts dashboard that separates sample data from prototype events.

| Process | Configuration |
| --- | --- |
| Next.js | API_BASE_URL for the private API and WEB_ORIGIN for the exact browser origin |
| FastAPI intent | INTENT_PROVIDER defaults to local. Gemini uses GEMINI_API_KEY and GEMINI_MODEL through the v1beta generateContent REST API via httpx. No Google SDK is required |
| FastAPI accounts | SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY enable hosted identity. ACCOUNT_DB_PATH stores sessions, profile, memory, cart, receipts, feedback and analytics in SQLite even with hosted login |
| FastAPI data | CATALOGUE_PROVIDER defaults to fixture. For postgres use DATABASE_URL as wte_reader and GROUP_DATABASE_URL as wte_groups for durable shared sessions. GROUP_DB_PATH overrides the local SQLite fallback |
| Seed process only | MIGRATION_DATABASE_URL is the owner connection for the [staging setup and seed](docs/DATABASE.md#supabase-setup-and-seed) |

For staging, use a dedicated empty project. Follow the migration dry run and role setup above, including assigning a unique password to wte_groups with psql. Keep owner credentials out of both app processes. Choose a structured-output Gemini model enabled for your Google project. The example model is a configurable default and availability may change.

Copy the API template once and fill in only the runtime variables described above. The separate root .env.db is for local Docker. Run the following in a private API terminal after editing the file. The first smoke check sends three synthetic prompts and can consume provider quota. Run only the checks you configured.

```sh
umask 077
cp -n apps/api/.env.example apps/api/.env
# Edit apps/api/.env privately before continuing.
uv run --project apps/api --env-file apps/api/.env python apps/api/check_providers.py gemini
uv run --project apps/api --env-file apps/api/.env python apps/api/check_providers.py supabase
uv run --project apps/api --env-file apps/api/.env uvicorn app.main:app --app-dir apps/api --port 8000
```

Start `pnpm web` separately. The Gemini check fails on local fallback. The Supabase check verifies email settings and reader counts only. To verify live isolation, use two synthetic student logins in separate browser profiles. Save different dishes, edit memory, join a shared group, complete a simulated order and submit feedback. Reload, restart the API, then sign in again. Verify each account sees only its own private data, the group result persists until expiry, and only an authorized analyst can read observed totals. Check hosted RLS with both identities before release.

### Browser coverage and limitations

After building, use the following optional Playwright projects in addition to Chromium.

```sh
pnpm exec playwright install --with-deps firefox webkit
WTE_BROWSER=firefox pnpm e2e
WTE_BROWSER=webkit pnpm e2e
```

The prototype uses generated illustrations and fictional catalogue data. Nutrition is illustrative. Allergy coverage is incomplete. Hosted sessions require reauthentication after expiry. SQLite needs durable single-host storage. Live provider checks, physical devices, Safari and production deployment remain unverified. See the [audit](docs/ENGINEERING_AUDIT.md) and [release checklist](docs/ROADMAP.md).

To isolate a malformed environment file, run `apps/api/.venv/bin/python apps/api/check_providers.py gemini --prompt-key` in an interactive terminal. Paste only the new key at the hidden prompt. This runs the application's structured extraction checks with gemini-3.1-flash-lite for this process only. It does not save the key or change the running server. If successful, set that exact model and key on separate assignment lines in the private API file and restart FastAPI. Revoke any key printed by a malformed file warning.

## FastAPI Cloud backend and Vercel frontend

The backend deploys from `apps/api` with Python 3.12, `uv.lock` and the `main:app` entry point. Use the existing local commands above for development. The cloud entry point protects application routes with a shared secret. The root and `/v1/health/live` are public process checks.

Keep `fastapi[standard]` in the runtime dependencies. Cloud starts the app with the FastAPI CLI installed from the project lockfile. To check startup locally, run `uv run --locked --no-dev fastapi run --host 127.0.0.1` from `apps/api` and check `http://127.0.0.1:8000/v1/health/live`. Stop the server with Ctrl+C.

From the repository root, run these commands in the same terminal. Select the intended team and a free plan if available. Check pricing before creating resources. The CLI links the directory to your app. Generate a shared secret with `openssl rand -hex 32`. Keep the generated key in your password manager and set it in both hosting dashboards. Use at least 32 random ASCII characters.

```sh
cd apps/api
uvx --from 'fastapi[standard]' fastapi login
uvx --from 'fastapi[standard]' fastapi deploy
```

Set **WTE_PROXY_SECRET** in FastAPI Cloud as a secret. Alternatively use the following Bash commands to enter the same key privately after linking the app.

```bash
read -rsp 'Shared secret: ' wte_secret
printf '%s' "$wte_secret" | uvx --from 'fastapi[standard]' fastapi cloud env set WTE_PROXY_SECRET --secret --value-stdin
unset wte_secret
```

The API returns 503 on protected routes until configured. Keep the default fixture catalogue and local parser for the public demo. Enabling Gemini sends redacted prompts to Google and consumes quota. Set INTENT_PROVIDER=gemini, GEMINI_MODEL=gemini-3.1-flash-lite and GEMINI_API_KEY as a backend secret only after configuring usage limits. The upload excludes local environment files. No database credentials are required for the demo.

Import the same GitHub repository in Vercel using the Next.js preset and root directory `apps/web`. Allow access to files outside the root so the build can read the workspace lockfile and shared contracts. Use the default Next.js output. Set the following variables and redeploy.

| Vercel setting | Value |
| --- | --- |
| API_BASE_URL | The HTTPS origin printed by FastAPI Cloud, without /v1 or /docs |
| WTE_PROXY_SECRET | Same secret as FastAPI Cloud, marked sensitive |
| WEB_ORIGIN | Exact HTTPS origin of the frontend, without a trailing slash |
| NEXT_PUBLIC_GUEST_DEMO | 1 for the guest demo with password forms disabled |

Visit the frontend's `/api/health`, then `/api/catalogue` to check both connectivity and the shared key. Try a private demo and ask for veg dosa under ₹150. Never expose the shared key to the browser. The Next.js proxy checks origins and passes authentication to FastAPI. The shared key protects the backend from direct access. Public frontend routes still need rate limiting before broad use.

**Storage limitation.** The cloud demo stores SQLite sessions, profiles, orders, feedback, analytics and groups in temporary files. Use one instance for demonstrations. Restarts and instance replacement can reset state, and replicas cannot share local files. Supabase Auth alone does not move the account ledger into PostgreSQL. Free plan availability and idle behavior depend on the host.

## Alternative single-container demo on Northflank

Use the root `Dockerfile` for a single guest-only web service. The separate `apps/api/Dockerfile` runs only FastAPI. The root image serves Next.js on port 3000, proxies to FastAPI on loopback, and uses synthetic data, local intent extraction and simulated checkout. No secrets or database provisioning are needed.

1. In Northflank, select Sandbox only if the dashboard confirms a zero-cost, continuously running service. Stop if it requires a paid plan. No uptime guarantee is assumed.
2. Create a project, then a combined build and deployment service. Connect only `shubhammavi0507-pixel/swiggy-whattoeat`, branch `main`. Use the repository root as build context and `Dockerfile` as the Dockerfile. Leave the start command unchanged.
3. Set one running instance without autosleep or scale-to-zero. Publish HTTP port 3000 with HTTPS at the edge. Set the HTTP readiness path to `/api/health`. Keep 8100 private. Do not upload either local environment file.
4. Open the generated HTTPS address. If the proxy rewrites the Host header, set WEB_ORIGIN to the exact public HTTPS origin without a trailing slash and redeploy. Select Try a private demo, search for veg dosa under ₹150 and complete a simulated checkout.

Guest state is temporary. Redeployment or container replacement can erase receipts and sessions. Use fictional inputs. The image deliberately disables password sign-in, registration and hosted providers. Keep this limited to demo use. For durable accounts, configure private storage and abuse controls before enabling registration.

To test locally with Docker from the repository root:

```sh
docker build -t wte-demo .
sh scripts/test-demo.sh
docker run --rm -p 127.0.0.1:3000:3000 -e WEB_ORIGIN=http://localhost:3000 wte-demo
```
