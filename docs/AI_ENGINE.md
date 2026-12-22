# Decision engine v1

## Intent boundary

Parse deterministic currency, time, diet and exclusion phrases first. Support “₹150 tak” (inclusive), “under ₹150” (14999 paise), “20 min”, “bahut bhook” (high hunger) and “kuch spicy” (spicy mood). Convert decimals exactly. Missing constraints remain unset. Prompt for ambiguous currency, conflicting values or unresolved restrictions. Leave unrecognized soft signals empty.

When enabled, send only redacted current text to Gemini with a fixed schema and a 15-second timeout (the standalone provider check allows 45 seconds and reports latency separately). Treat text as untrusted data. Accept only known intent fields with source spans matching input. Reject extra keys, invalid enums, unsupported numeric evidence and attempts to override saved restrictions. Merge explicit deterministic constraints first. Timeouts and invalid output retain the local result. Recognized injection patterns skip the provider and request a clean food prompt. Never send order history or identifiers. Never render model prose, dish names, prices or links. Search accepts only confirmed filters.

### Implemented extraction rules

- The deterministic parser normalizes Unicode and Devanagari digits, separates delivery and group quantities from currency, then handles exclusion and allergy phrases before matching wanted foods. Strict time limits subtract one whole minute. A dish alone sets no diet. A gym visit sets no protein goal.
- `INTENT_PROVIDER=local` is the default. The Gemini adapter sends the current text with common contact details and identifiers masked. Redaction is best effort. Each returned field requires a verbatim span. Local normalization verifies numbers and restrictions against the whole request. Explicit dish and cuisine phrases outside the vocabulary can extend search terms. Gemini cannot supply catalogue records, prices or executable instructions.
- `source=gemini` means validated evidence contributed. Missing configuration, timeouts, rate limits, service errors and invalid evidence produce `source=local` and a machine-readable fallback reason. HTTP 429 pauses calls in that worker for 1–300 seconds using numeric Retry-After or a 30-second default. No immediate retry.
- The demo blocks allergen requests, unverified ingredient exclusions and Jain restrictions. Supported dish exclusions use name matching. Unknown wording may be missed by the finite vocabulary. Never use the parser as an allergy safety guarantee. Meal type and nutrition goals beyond protein and calories are informational in this demo.

## Eligibility and pricing

Intersect saved and confirmed dietary rules. Vegan accepts vegan only, vegetarian accepts vegan and vegetarian, unrestricted accepts all. Exclude declared allergens and unknown allergen coverage when exclusions exist. Require matching campus, active service and stock, known diet and ETA within any time cap. Use the upper ETA estimate. Recheck on checkout.

Use integer paise. For one restaurant, subtotal S is the sum of unit price times quantity. Packaging P is per unit. Delivery D is flat per basket. Filter coupons by restaurant, active half-open interval and minimum S. Discount C is the largest eligible fixed amount capped at S, ties by ascending coupon ID. No stacking. Demo tax T is 5% of S − C rounded half up once to paise. Charge platform fee A once per basket. Final F = S + P + D + A + T − C. This is a synthetic policy, not tax advice.

Example with S=12000, P=500, D=1500, A=300 and C=2000 gives T=500 and F=12800 (₹128). Without the coupon F=14900. A ₹130 cap admits only the discounted quote. Compare F to the cap before ranking. Search enumerates single portions and unordered pairs of distinct available dishes at one restaurant. Each line must pass all hard constraints. The meal ETA is the slower dish. A named food search requires every search token somewhere in the combined dish names or cuisines. The assistant’s quick shared-dish preview remains available. The group page evaluates individual meals.

## Explainable ranking

Set the API environment variable MATCH_WEIGHTS to a JSON object with integer weights totaling 100. Unspecified weights keep their defaults. Invalid configuration stops startup. Missing budget, preference, hunger, variety or rating inputs earn half credit.

| Component | Default | Fraction awarded |
|---|---:|---|
| budget | 30 | Remaining fraction of the cap after final charges |
| preference | 25 | Mean requested taste matches, cuisine match, dish match and supported nutrition ratios. High protein saturates at 25 g and low calorie gives full credit through 350 kcal, then 350 divided by kcal |
| hunger | 15 | Exact portion 1, adjacent 0.5, opposite 0. Total weight below 200 g is low, 200–339 g medium, 340 g and above high |
| delivery | 15 | Remaining fraction of the time limit. Without a limit use a 60-minute scale floored at zero |
| variety | 10 | Fraction of dishes outside explicitly supplied recent picks |
| rating | 5 | Synthetic rating in tenths divided by 50 |

Compute exact rational contributions, round the total half up and distribute leftover whole points to the largest fractional remainders in table order for ties. At ₹128 against ₹256 with matching taste and portion, 15 of 30 minutes, neutral variety and 4/5 rating, the raw total is 15 + 25 + 15 + 7.5 + 5 + 4 = 71.5. The display shows 72.

Rank by descending score, ascending final price, ascending ETA and stable ordered dish IDs. Optimization moves price first. Return at most three eligible meals. Surprise selects one using seed modulo shortlist length. The minimum amount before the cap is informational on an empty result. Never present a more expensive meal as valid. The variety toggle uses only IDs from the just-shown shortlist.

## Food memory

Memory defaults off. On opt-in track the most recent ten delivered simulations placed after the consent boundary. For a cuisine seen in k of n such orders use (k+1)/(n+2), counting a cuisine once per order. Round to an integer percentage. For example two completed orders of the same cuisine give 75. An explicit score replaces the learned value. Unseen cuisines are neutral at 50. Only the last 20 unique eligible dish IDs feed the variety component, together with any explicit shortlist avoidance.

For a single-restaurant meal, add (cuisine score − 50) / 200 to the preference fraction. Add the average dish vote divided by five, treating missing votes as zero. A listed disliked ingredient subtracts 0.4 once. Limit the aggregate change to ±0.5 and the resulting fraction to [0, 1]. A neutral dish with cuisine weight 75 and one positive vote gets 0.825 before weighting. Votes replace earlier votes for the same dish. Repeating the same vote removes it. Name matching is incomplete and is never evidence of allergen safety. Explicit restrictions are filtered before scoring. Only food selections and explicit feedback inform taste scores. No medical or sensitive traits are derived.

Opt-out clears learned signals. Reset also clears manual cuisine overrides, dislikes and feedback. Diet is managed separately to avoid relaxing a hard restriction.

## Groups and mess

Require 2–6 confirmed members. For each active campus restaurant enumerate one dish per member in join order. Apply diet, stock, allergens, exclusions, required dish and the strictest delivery limit. Consider each active fixed discount and zero. Split delivery, platform and coupon amounts independently in integer paise, awarding spare paise in join order. Each diner pays their own dish and packaging. Assign tax as the difference between successive rounded cumulative taxes on discounted food. Reject any share above its own cap. Verify every finalist against the canonical basket quote, including coupon eligibility. The synthetic coupons are small enough to split without exceeding any diner’s food price.

For a fixed coupon and prefix length, merge states with identical net subtotal, minimum score and usage of scarce dishes. Retain the highest combined score then lowest cost. Rank complete proposals by highest minimum satisfaction, highest sum and lowest total. UUID order resolves remaining ties. Savings compare the same dishes quoted separately, each with its own eligible coupon, against the shared quote. Negative savings are displayed as extra cost.

For example, two ₹45 idli servings have ₹6 packaging, ₹8 delivery, ₹3 platform fee, ₹10 coupon and ₹4 tax. Each pays ₹50.50. Two separate ₹61.25 quotes cost ₹122.50, so the group saves ₹21.50. A ₹50 cap disqualifies that allocation.

For the current IST window, inclusive of start and exclusive of end, check the verified prepaid main dish. Sides alone are insufficient. Personal submissions require confirmation and prepaid coverage. Check explicit diet and dish requests, listed dislikes, meal type, taste, cuisine and portion. Unverified requirements block a positive mess recommendation. Show avoided cost equal to the selected eligible alternative’s F only if a compatible included dish exists. Do not infer prep time or call a missing menu free. Keep mess decisions separate from orders.

### Generation outages

A 503 without Retry-After gets one retry after one second, using the same model, redacted text and original deadline. A second 503 or an app timeout pauses hosted extraction for 30 seconds in that worker. A 503 with Retry-After skips the retry and uses the server delay for numeric values up to five digits, otherwise 30 seconds. During the pause the local parser still evaluates each new request. The next request after the pause tries Gemini again. The standalone check exits unsuccessfully on local fallback because it specifically verifies live structured extraction.
