# Judge briefing • Swiggy WhatToEat

Use the main deck for the pitch and slides 19–23 for follow-up. The prototype is independent. Menus, money and fulfilment in this demo are synthetic.

## 1. Why can't Swiggy simply use ChatGPT?

It could use a language model for understanding. A model alone cannot attest to stock, coupon eligibility or the final bill. Our backend owns those checks and can make the same pricing decision with Gemini disabled. A different model could implement the same extraction contract.

## 2. How does this differ from ordinary filters?

A ₹100 menu filter can admit the ₹90 Mushroom Roll. It costs ₹102 in our Bengaluru fixture. Our search prices the candidate first and removes it. A second distinction is comparing a paid option with a prepaid campus meal.

## 3. Why college students?

A campus combines constrained budgets, shared dining, fixed serving windows and a prepaid alternative in a small geographic area. That makes it possible to test a specific decision repeatedly. We still need evidence about how frequently students encounter the problem.

## 4. How have you validated demand?

We have verified software behavior. We found no completed campus study in the project. Recruit consenting residents and commuters, observe matched tasks in counterbalanced order, count failures and report sample size, medians and uncertainty. Ask about a recent decision before showing the solution to avoid leading participants.

## 5. How could Swiggy earn money?

Test a fee on incremental fulfilled orders with authorized partners while keeping student discovery free. Determine how many orders displaced existing demand. A mess choice creates no order revenue. The slide’s ₹27,000 represents a change in gross basket value only.

## 6. Is the business sustainable?

That is a pilot gate. Estimate partner income less incremental delivery, support, platform-funded discounts, model calls and variable infrastructure. Include calls on sessions without orders. Subtract campus operating and acquisition costs at the cohort level. Stop expansion if contribution and retention cannot cover them.

## 7. How does Food Match Score work?

Filter hard constraints, then combine six normalized values using weights of 30, 25, 15, 15, 10 and 5. Round the exact sum half up and distribute whole points by largest remainders. For Sev Puri the raw contributions are 10.05 + 25 + 7.5 + 8.25 + 5 + 4.5 = 60.30. See appendix A.

## 8. Why these weights?

The defaults prioritize money left and expressed preferences. They are a design hypothesis, not learned coefficients. Test alternatives against time, satisfaction and selection while holding hard rules constant. MATCH_WEIGHTS must sum to 100. An invalid configuration fails validation.

## 9. How does group optimization work?

For two to six confirmed diners, consider one dish each from one common restaurant. Search stock-feasible assignments across coupon options. Merge equivalent partial states by net subtotal, minimum satisfaction and scarce stock use. Maximize the minimum score, then combined score, then minimize cost. Check the finalist against the ordinary basket quote.

## 10. How are shares and savings calculated?

Each diner pays their own food and packaging. Split delivery, platform and discounts equally in paise with remainders in join order. Charge tax by consecutive differences of rounded cumulative tax. The slide’s four shares add to ₹217.25. Separate quotes for those meals cost ₹271.25. The ₹54 difference includes coupon effects, so only ₹24 is the delivery fee difference in this example.

## 11. Why does the protein-seeking diner get idli?

High protein is a soft goal and the score saturates at 25 g. The optimizer balances it against cost, time and the other diners’ satisfaction. Idli Sambar contributes 8 g in the synthetic catalogue. A medically necessary protein minimum is outside this prototype. The preset group screenshot uses other profiles.

## 12. What prevents AI hallucinations?

The extractor can return schema fields supported by input spans. Local rules retain explicit limits. Unrecognized keys and invalid evidence are rejected. Restaurant records and prices always come from the provider and quote service. This does not eliminate every language misunderstanding, so extracted choices remain visible.

## 13. What happens when Gemini fails?

Timeouts, quota responses and invalid output fall back to the local parser. The adapter uses a bounded retry for certain 503 errors and a pause after rate limits. The local parser has finite vocabulary. A missing catalogue or quote cannot be solved by guessing a meal.

## 14. How do you ensure final-price accuracy?

The fixture policy uses integer paise, per-unit packaging, one delivery and platform charge, the best eligible fixed discount and 5% half-up tax on discounted food. Checkout revalidates the quote. Production would require authorized live quotes and renewed confirmation on changes. The demo tax rate is illustrative.

## 15. What if no meal fits?

Show the limiting condition. A lower bound can explain a price failure. Suggest a single dish or invite the student to revise the cap. Never silently increase a cap or return an invalid result. A group may have no feasible shared restaurant.

## 16. Are dietary restrictions safe?

Known diet rules and supported exclusions filter candidates before ranking. The catalogue lacks verified allergen and cross-contact information, so recognized allergy requests block recommendations. Unknown language can be missed. The prototype cannot certify food as safe for an allergy.

## 17. How do you protect student information?

Server-side credentials, HttpOnly sessions, account ownership checks and scoped group views limit access. A provider receives the current prompt with best-effort redaction. Order histories stay out of the model request. Before wider use, add independent privacy review, retention enforcement, abuse limits and durable storage.

## 18. What is hard to replicate?

The useful combination is campus context, a verifiable bill and individual fairness in a shared order. Each component can be copied. A longer-term advantage would depend on reliable campus data and partner operations, which still need to be developed.

## 19. How would you integrate with Swiggy?

Start with approved read access to menus, availability and serviceability. Request a current quote including user-specific eligibility before showing a price. Pass an authorized basket to existing checkout after confirmation. No Swiggy API, payment or fulfilment integration is active here.

## 20. How would you scale to hundreds of campuses?

Partition discovery by service area, keep volatile prices out of long-lived caches and revalidate stock. Move local account files to shared transactional storage. Benchmark pair enumeration and group search at peak demand, then expand in stages. A hundred-campus multiplication is a sensitivity example, not capacity evidence.

## 21. What was actually implemented?

We captured private guest entry, browsing, a Hinglish request, ranked recommendations, a fee breakdown, cart, simulated checkout, confirmation, preset group optimization, weekly mess, memory and synthetic analytics. The repository also contains optional provider adapters and a PostgreSQL schema. This run used local rules and fixtures.

## 22. What are the remaining limitations?

No validated campus demand, live Swiggy catalogue or production payment flow. Hosted access was not independently verified. Local SQLite state can disappear after replacement and cannot serve independent replicas consistently. Live Gemini, hosted Supabase and production load remain separate verification tasks.

## 23. Why recommend the mess if it loses an order?

Separately measure appropriate prepaid choices, return visits and incremental contribution. Compare cohorts over time. If trust does not generate repeat value, the commercial hypothesis changes, but the student should still see an honest prepaid option.

## 24. Does food memory train a model?

No. Opt-in history uses up to ten delivered simulations and up to twenty recent dish IDs. For a cuisine present in k of n orders, the smoothed weight is (k + 1)/(n + 2). Explicit overrides take precedence. Votes and name-based dislikes change preference fit by a combined maximum of ±0.5. Reset leaves dietary rules in place.

## 25. What does the dashboard actually measure?

Selection counts viewed decisions that lead to a shortlist addition. Conversion divides linked simulated orders by all requested decisions, including empty results. The dashboard measures mean time to first selection among selected decisions. Our proposed trial separately measures median decision time and incomplete attempts. Generated analytics and observed prototype activity are distinct.

## 26. What exactly are you asking judges to support?

A consented single-campus usability study and an introduction to a menu owner. If students understand the totals and choose faster, seek approval for a limited trial with five to ten restaurants. Pre-register conversion, contribution and safety thresholds before expanding.
