# Proposed API v1

Implemented routes include health, accounts, simulated checkout, groups, recommendations and synthetic browsing. Next.js exposes GET /api/health and the fixed /api/catalogue bridge. See [local verification](../README.md).

## Read-only synthetic browsing

All GET routes below are public on FastAPI and return demo_data=true and simulated=true. Catalogue rows carry synthetic=true. These endpoints have no access to student history, sessions or orders.

| Path | Query | data |
|---|---|---|
| /v1/health/live | None | Process status |
| /v1/health/ready | None | Active provider has a readable, populated catalogue or 503 |
| /v1/campuses | None | Campus array sorted by name |
| /v1/restaurants | campus_id required | Page of restaurant, pricing and coupon records |
| /v1/foods | campus_id required, optional restaurant_id, diet, taste, budget_paise and max_minutes | Page of dish and single-serving quote sorted by final amount then UUID |
| /v1/mess/menu | campus_id required, optional ISO weekday 1–7 | Weekly windows with verified items, sorted by day and start minute in Asia/Kolkata |

Both paged routes accept q (case-insensitive name substring), cuisine (exact, case-insensitive), limit (1–100, default 20) and offset (0–10000, default 0). Pages contain items and total before slicing. Unknown campus or out-of-campus restaurant returns 404. Invalid, unexpected or repeated filters return 422.

Diet accepts vegan, vegetarian (includes vegan) or non-vegetarian. Omit it to see all. Taste accepts spicy, sweet, savoury, tangy, mild, smoky or creamy. Time and final cost caps are inclusive. A zero budget returns no paid matches. A single idli sambar at 4500 paise plus 300 packaging, 800 delivery, 225 tax and 300 platform fee totals 6125 paise. A 4500 cap excludes it. See [pricing rules](AI_ENGINE.md).

FastAPI paths below use /v1. Browser clients go through the same-origin Next.js proxy. JSON uses snake_case, UUID identifiers, RFC 3339 timestamps and integer INR paise. Catalogue success includes data, request_id, demo_data and simulated flags. Synthetic catalogue results always set demo_data. Health, synthetic browsing and session initiation are public. Authenticated routes require a validated bearer session. Student operations are owner-only unless explicitly shared.

## Food intent

Public demo operation `POST /v1/intent` accepts exactly `{"text":"Four people, no pizza, budget 400."}` with any nonblank request of 1–500 characters. Unknown fields, non-string input and disallowed control characters return 422. The Next.js bridge uses `POST /api/catalogue?action=intent`. The API success envelope contains this example data object.

```json
{
  "hard_constraints": {
    "budget_paise": 40000, "budget_scope": null, "diet": null,
    "excluded_foods": ["pizza"], "allergens": [],
    "max_delivery_minutes": null, "group_size": 4
  },
  "soft_preferences": {
    "tastes": [], "hunger": null, "meal_type": null,
    "cuisines": [], "nutrition": [], "foods": []
  },
  "clarification_question": null, "source": "local", "fallback_reason": null
}
```

Group size accepts 1–100. The demo can quote up to six. Only explicit scope produces `total` or `per_person`. The assistant asks for missing scope before dividing a group budget. A clarification blocks quoting. Provider failure returns HTTP 200 with local interpretation and a reason. See the [generated schema](../packages/contracts/openapi.json) for all enums. There is no conversation ID, stored prompt or model-authored recommendation.

## Implemented mess comparison and memory

GET /v1/mess/menu includes main_id for each window or null if no verified main exists. POST /v1/recommendations/mess accepts the recommendation request and a required window_id. The selected window must belong to campus_id. The same-origin proxy uses action=compare. Results include up to three cheapest qualifying options and a mess comparison. Standard solo recommendations also compare the active window. The optional entry contains window_id, name, diet, included and checked flags plus optional cuisine, taste, portion and ingredients. A mismatched personal entry on the comparison endpoint returns 422. Personal entries never change canonical records.

The mess object includes status (mess, planned, alternative or unknown), active, personal, dish, reason and additional_paise. Only a confirmed compatible active meal with a paid match carries the first match’s final price as additional spending. A valid prepaid meal may still be recommended when there are no affordable delivery options.

Optional memory carries cuisines mapped to integer scores 0–100, disliked ingredient strings and feedback mapped from dish UUIDs to −1, 0 or 1. Recent ordered IDs use recent_ids. The profile stores editable state. The browser computes consent-filtered summaries.

## Stateless UI previews

GET /api/catalogue?campus=UUID returns campuses, selected campus, restaurants, food listings and mess windows. The initial campus is Bengaluru. Requests fetch up to 100 restaurants and 100 dishes, enough for every current campus. Extend pagination before growing the catalogue beyond this limit.

POST /api/catalogue?action=matches and POST /api/catalogue?action=quote forward only JSON to the corresponding FastAPI endpoints. Neither accepts client prices or writes private records. The UI sends the parsed preferences without raw assistant messages. Use the generated OpenAPI contract for field types.

| Endpoint | Input | Output |
|---|---|---|
| POST /v1/demo/matches | campus_id and 1–6 people with optional budget in paise, diet, minutes, mood, hunger, term, excluded_foods and soft preferences | Up to three eligible dish IDs with one serving per person, score, quote, exact shares and individual point breakdown for solo searches |
| POST /v1/demo/quote | campus_id and unique lines of id and quantity | Current single-restaurant basket quote with validated stock, coupon and expiry |

The catalogue provider is the source of prices. Preferences and weekly target belong to the signed-in student. These public calculations do not authorize checkout, authenticate students or guarantee inventory. Only authenticated checkout writes a simulated receipt.

## Validation and errors

Reject unknown fields, coerced types, duplicate item IDs and invalid references. Validate headers, body, path and query parameters. Limit JSON to 32 KiB. Text is trimmed to 1–500 characters. Positive caps and targets range from 1 to 10000000 paise. Time is 1–180 minutes. Quantities are 1–20 per dish with at most 20 lines. Use campus catalogue IDs for cuisines and allergens. Validate dates and enums on the server. Never accept price, score or role overrides.

Return 200 for reads and updates, 201 for creation. Error body includes error.code, error.message, optional error.fields and request_id. Use 401 for invalid sessions, 403 for insufficient role, 404 for absent or private resources, 409 for stale versions, invalid transitions or checkout conflicts, 422 for validation errors, 429 with Retry-After for throttling and 503 for unavailable dependencies. Empty searches return 200 with reasons. No stack traces.

## Shared records

- Filters contain optional budget_paise (0 allowed for a strict upper bound of one paisa), max_minutes, mood (spicy, comfort, light, sweet), hunger (low, medium, high), diet (vegan, vegetarian, unrestricted) and excluded_allergen_ids. Profile restrictions always apply.
- Quote contains subtotal_paise, packaging_paise, delivery_paise, platform_paise, tax_paise, discount_paise, total_paise, coupon_id or null, policy_version and expires_at. Valid for at most five minutes or until coupon expiry.
- Match contains dish_id, restaurant_id, display names, eta_minutes, quote, score, components with points and reasons, and rank. Cart contains version, lines, active filters and quote or null when empty.

## Proposed operations outside the current account contract

| Method and path | Input | Result and checks |
|---|---|---|
| GET /health/live and /health/ready | None | Process and database readiness respectively |
| POST /demo/sessions | persona student or analyst | Demo only. Issue isolated session to proxy |
| DELETE /session | Current session | Revoke session and clear proxy cookie |
| GET /campuses | None | Selectable campus IDs and names |
| GET or PUT /me | PUT campus_id, diet, excluded_allergen_ids | Profile and valid filter options. Reject campus switch with active cart or group |
| POST /intent | text | hard_constraints, soft_preferences, clarification_question, source and fallback_reason |
| POST /recommendations | campus_id and optional text or structured preferences | Up to three campus meals |
| POST /recommendations/refine | Previous preferences in previous and the same search fields | Tighten limits, union exclusions and allergens, retain the stricter diet |
| POST /recommendations/optimize | Same search fields | Eligible meals ordered by final price first |
| POST /recommendations/surprise | Same search fields and optional nonnegative seed | One reproducible eligible pick |
| GET /mess | decision_id, optional dish_id from matches | Current menu, compatibility, included status and optional avoided_paise |
| POST /decisions/{id}/mess | menu_item_id | Revalidate availability and ownership. Record one terminal mess choice |
| GET or PATCH /me/memory | PATCH enabled or cuisine_id and weight | Consent and effective weights. Edits require consent and weight 0–1 |
| DELETE /me/memory | None | Reset learning and overrides, return neutral state |
| POST /groups/preview | campus_id, people with 2–6 complete preferences | Public, stateless full proposal for synthetic profiles or null |
| POST /groups | campus_id, name | Host membership and one-time display of invite code valid 30 minutes |
| POST /groups/join | campus_id, name, code | Same-campus membership, revision and join position |
| PUT /groups/{id}/preferences | revision, preferences | Member’s own preferences and new revision |
| GET /groups/{id} | Membership | Revision, confirmation counts and own inputs |
| POST /groups/{id}/consensus | Host supplies revision | Compute and save proposal or conflict. Reject expired, stale or incomplete group |
| GET /groups/{id}/consensus | Membership | Shared restaurant, meals, savings, own share and minimum score, or conflict |
| GET or PUT /cart | PUT version, decision_id and replacement array of dish_id and quantity | New cart and server quote. Empty array clears. Use available dishes from the same open decision |
| POST /checkout | cart_version, acknowledge_weekly_overage and Idempotency-Key UUID header | Simulated receipt. Revalidate filters and quote. On conflict return reason and refreshed cart if available |
| GET /orders/{id} | Owner | Receipt lines, price breakdown and simulated status |
| GET or PUT /me/budget | PUT weekly_target_paise | Current week bounds, target, spent, signed remaining and order summaries |
| GET /analytics | Analyst, authorized campus_id, from and to local dates | Summary and daily series for half-open range of 1–90 days |

## Implemented student account contract

FastAPI exposes /v1/account. Next.js accepts GET /api/account for me and POST /api/account?action=ACTION for the listed mutations. Send X-WTE equal to 1. Mutations require same-origin JSON, up to 64 KiB. The proxy ignores caller authorization and uses only the HttpOnly cookie. Account responses use direct JSON and return 200 on success. See [generated types](../packages/contracts/api.d.ts).

| Action | Input | Result |
|---|---|---|
| register, login | email and 8–128 character password | Proxy sets an opaque cookie. verified=false means check email and sign in later. |
| demo | Empty object | New guest in local mode only |
| me | GET with optional session | demo, remaining_seconds and state or null. State contains profile including cart, orders, guest, version and binding. Invalid bearer returns 401. |
| save | version, profile excluding orders | Validated profile replacement, including campus, diet, memory, cart lines, cap and coupon. Returns updated state. |
| quote | version and coupon, empty string selects best eligible offer | Current server bill. Invalid coupon returns 422. |
| checkout | version, quote, acknowledge_weekly_overage, UUID Idempotency-Key header | Receipt and updated state. Reject stale version or changed quote with 409. Acknowledgement cannot bypass an order cap. |
| feedback | order_id and rating from 1 to 5 | Updated state. Unknown and foreign orders both return 404. |
| logout | Empty object | Revoke session and expire cookies |

Save, quote, checkout and feedback require X-Session equal to the binding from me. Binding prevents stale tabs writing to another login. Identity always comes from the bearer. For example, a Bengaluru Masala Dosa costs 8500 − 1000 CAMPUS10 + 375 tax + 500 packaging + 800 delivery + 300 platform = 9475 paise. A 9474 cap blocks checkout. The receipt can only be rated by the ordering student.

## Group demo access

All /v1/groups operations except preview require a 256-bit random browser capability sent as a hex bearer token. The Next.js /api/groups bridge generates it on creation or joining, stores it in a scoped HttpOnly SameSite=Strict cookie and ignores incoming authorization headers. HTTPS uses Secure. Mutations require a matching origin and every browser request requires the custom X-WTE-Group header. Responses are private and uncached. This is per-browser demo identity, independent of future Supabase login.

The host receives a 12-character code once. Membership uses zero-based position, with 0 reserved for the host. Submit a required integer budget in paise plus optional diet, hunger, soft.tastes, allergens, term and minutes as preferences. Each save confirms that member and invalidates any result. Join and proposal writes also advance the revision. Refresh before retrying a 409. Missing membership or an expired invite returns 404. Only the host can compute consensus. A valid but infeasible search returns conflict=true. No order is placed.

## Implemented recommendation examples

These public demo operations are stateless. POST the following JSON to /v1/recommendations. The assistant uses /v1/intent first and submits confirmed structured preferences through the same-origin catalogue proxy. A direct caller can supply text for server-side extraction.

```json
{"campus_id":"CAMPUS_UUID","text":"Filling veg lunch under ₹150 in 25 minutes","mode":"auto"}
```

Replace CAMPUS_UUID with an ID from GET /v1/campuses. Mode accepts auto, single or combo. Optional recent_ids accepts up to 20 dish UUIDs. Pass the returned preferences as previous for /v1/recommendations/refine.

```json
{"campus_id":"CAMPUS_UUID","previous":{"diet":"vegetarian","budget":14999,"minutes":25},"preferences":{"minutes":20,"term":"dosa"}}
```

Data includes preferences, optional intent, matches, limitation, alternatives and minimum_paise. Each match carries ordered dish_ids and names, the first dish_id for compatibility, eta_minutes, rating_tenths, a full quote, shares, normalized fractions, integer points, score and grounded reasons. On a valid but infeasible request matches is empty. The minimum excludes the budget check. Unknown campus returns 404 and malformed requests return 422. These endpoints do not store search history or issue authorization for checkout.

## Checkout retries

Retry a lost checkout response with the same key and identical body. Replay the stored receipt before checking cart version. Reusing a key with a different body returns 409. After a user confirms a revised quote use a new key.

## Product analytics

These POST operations use the account bridge, bearer session and X-Session binding. Both require a valid campus. The account state includes reporting_id and analyst_campuses. Grants are read server-side on each observed report request.

- `/v1/account/event` accepts kind (recommendation_requested or recommendation_viewed), campus_id and decision_id UUIDs, optional integer budget in paise and a category label. Only recognized categories survive validation. Repeated signals deduplicate by campus, account, decision and kind. A view before a request returns 409.
- `/v1/account/save` accepts optional decision_id for cart and mess attribution. A successful add can record recommendation_selected and cart_item_added. The backend derives feedback_submitted from new or revised recommendation votes and order ratings.
- `/v1/account/quote` accepts checkout=true to record checkout_started once per account revision. Checkout records simulated_order_completed atomically with the receipt. Creating a shared room and finding its first feasible proposal record group_created and group_optimized.
- `/v1/account/analytics` accepts `{"source":"synthetic","campus_id":"<uuid>","start":"2026-12-16","end":"2026-12-22"}`. Source is synthetic or observed. Dates are inclusive IST, 1–90 days. Invalid intervals return 422, missing campus grants return 403. Returns aggregate counts, funnel, daily rows, distributions and metric inputs without personal identifiers. Empty reports have zero counts and nullable averages. See [metric definitions](BUSINESS_MODEL.md).

## Checkout quote validation

Request a fresh bill through the authenticated account quote endpoint before checkout. Submit that exact quote, including the timezone-aware expiry and integer paise, with the same account session and version. Extra fields and coerced monetary strings are invalid (422). A newer quote from another tab supersedes the earlier bill. For a conflict (409), reload account state, review a new quote and confirm again with a new idempotency key. Retry a lost response with the unchanged body and original key.
