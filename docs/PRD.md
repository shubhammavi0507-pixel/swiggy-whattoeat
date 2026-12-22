# Product requirements — Swiggy WhatToEat

**Planning draft · hackathon scope**
Help an Indian college student decide what to eat between classes or with hostel friends. A successful decision ends in an affordable simulated order or an explicit choice to eat at the mess. A safe empty result is preferable to an unsafe suggestion.

## Demonstration journey

A student types “Veg, filling, under ₹150, class in 25 minutes.” They see the final amount, arrival estimate and reasons for each match. They compare lunch at the mess, choose a dish, inspect every charge and simulate checkout. Their weekly balance and next suggestions reflect that choice. Friends can separately agree on one shared dish. An analyst sees aggregate outcomes.

## Account access

Students can register, set campus, name, food preference and budget, sign out and return to their saved cart. Guest sessions start empty and stay isolated. Login is required for personal routes. An expired or different session cannot read another student's profile, cart or receipts, or rate their orders. Confirmed orders support editable one-to-five-star feedback.

## Acceptance criteria

Each numbered row is a release requirement. Amount limits are inclusive unless the student explicitly says “under”. Time includes preparation and travel.

| ID | Feature | Observable pass conditions |
|---|---|---|
| F01 | Food assistant | Extract budget, diet, exclusions, allergens, delivery limit and group size separately from taste, hunger, meal type, cuisine and nutrition goals in supported English, Hindi and Hinglish phrases. Leave missing values unset. Show editable interpreted filters before search. Ask about conflicting or unsupported constraints. The scripted journey works with Gemini disabled. |
| F02 | Personal recommendations | Return up to three available campus meals including single dishes and two-item combinations in stable order. Changing mood, hunger or recent picks can change their order. Exclude incompatible diet, allergen, time and cost matches. With no match, show a reason and editable filters without silently relaxing them. |
| F03 | Budget optimization | Show item cost, delivery, packaging, platform fee, tax, discount and final INR total. Exclude items over the cap after charges. Offer cheapest-first sorting and apply the best eligible coupon automatically. Recalculate after every quantity change. |
| F04 | Food Match Score | Every result shows a score out of 100. Expanding it reveals each contribution and a reason grounded in actual inputs. Displayed points add up to the score. Equal inputs reproduce the order. |
| F05 | Group consensus | A host invites 1–5 friends by expiring code. Each confirms private limits and preferences. Show one restaurant, one compatible meal per student, estimated savings and the lowest satisfaction score after all confirm. Share breakdowns are private to each participant. If none qualifies, explain the conflict without revealing individual restrictions. |
| F06 | Mess intelligence | Show today and all seven days for the selected campus, the current meal window, dishes and dietary compatibility. Support personal structured menu replacements with edit and restore. Compare an included meal with a paid alternative and show avoided cost. Outside a window or without verified menu data show availability as unknown. Choosing mess records a decision with zero spend. |
| F07 | Food memory | Allow explicit opt-in, inspection, correction and reset of preference weights. Students can edit favourite cuisines, disliked ingredients, explicit diet and per-dish feedback. Reduce repeat suggestions. Never infer health conditions or sensitive traits. Only completed simulated orders after opt-in affect learned tastes. Reset removes learned influence immediately while preserving the spending ledger. |
| F08 | Cart and checkout | Add, change quantity and remove items from one restaurant. Block mixed restaurants, empty checkout, unavailable items, excess cost and stale quotes. Require reconfirmation after a change. A double submission produces one receipt and one simulated delivery timeline. |
| F09 | Student budget | Set or edit a weekly INR target. Show spent, remaining or overage and order breakdown for the current campus week. Refresh after checkout. Warn before exceeding the weekly target. Keep the per-order cap binding. |
| F10 | Business analytics | An analyst can select campus and date range and see decision counts, conversion, mess uptake, simulated order value and average basket with a Recharts visualization and accessible table. Empty ranges show no data. Students may explore generated scenarios. Only authorized analysts can retrieve observed aggregates for assigned campuses. Display separate sources, all nine product measures and explicit simulation labels. Filtering a report must preserve the student’s campus and cart. |

## Experience and boundaries

- Use Plus Jakarta Sans, #FFF9F4 surfaces and #FC8019 accents. Pair bright orange with dark text for contrast. Use restrained spacing, clear dish imagery and a prominent final amount. Avoid generic dashboard grids, decorative gradients and nonessential motion.
- At 360 px width keep filters, results, expandable explanations and cart actions usable without horizontal scrolling. Support keyboard navigation, visible focus, labelled inputs, 44 px touch targets and WCAG AA contrast. Preserve input on retry and announce loading and errors.
- Label synthetic content “Demo data” on all surfaces including receipts and reports. Mark checkout and delivery as simulated. No real payments, live restaurant integration, medical allergy guarantees, shared payment collection or automatic ordering. The group result is a proposal only.
- English and common Hinglish phrases are the first language scope. Campus schedules and prices are synthetic. All thresholds and formulas below are proposed defaults for validation.
