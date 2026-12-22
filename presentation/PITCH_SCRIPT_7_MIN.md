# Full pitch • 5–7 minutes

Use the main slides in order. Pause on the quote and the four shares. The appendices are for questions.

## 1 • Opening • 0:00

It's 9 PM. You have ₹100 left, an assignment due, and hundreds of food options on your screen. The problem isn't finding food anymore. The problem is deciding what to eat.

We built Swiggy WhatToEat around that moment. This is an independent hackathon proposal for India’s college students.

## 2 • The checkout surprise • 0:23

Imagine a student who’s eaten dal and rice twice this week. She spends ten minutes looking for a change. A ₹90 Mushroom Roll catches her eye. Our demo catalogue puts that roll at ₹102 after charges and a discount. She’s over budget and back where she started. This is an illustrative story.

## 3 • The missing decision • 0:48

A filter can find a vegetarian restaurant. Our student still has to check whether dinner will arrive before class, whether a friend can afford a share and whether the bill will change. We think that work belongs earlier in discovery. How would we find out if students agree?

## 4 • Evidence we need • 1:10

We have a prototype and a research plan. We still need campus evidence. We’d ask students about their most recent abandoned cart, then watch them choose meals using both approaches in alternating order. We’d time each decision and check whether they understood the total. An abandoned task counts too.

## 5 • The alternative • 1:33

Swiggy helps students order food. WhatToEat helps students decide what to order. We tried a spicy vegetarian request capped at ₹100. The app found Sev Puri for ₹66.50. Before class is a useful clue, but we’d need an actual deadline to enforce a time limit.

## 6 • The product • 1:56

These are local screenshots. The student can correct the extracted preferences, compare three ranked options, inspect a score and add one dish. Checkout recalculates the bill. We completed this path through a simulated receipt. No payment was taken and no restaurant received an order.

## 7 • Understanding • 2:17

Here is what our local parser actually heard in Hinglish. Ten thousand paise and vegetarian are hard constraints. Spicy is a preference. The time field is empty. Gemini can help extract intent when configured, but a model cannot create a restaurant or quote. Those come from the catalogue.

## 8 • The bill • 2:40

Start with ₹50. Delivery adds eight, packaging three, the platform three and demo tax two rupees fifty. No coupon qualifies. The final bill leaves ₹33.50. That same arithmetic rules out our ₹90 roll. The student can trust the cap within this simulated pricing policy.

## 9 • Ranking • 3:02

Among eligible meals, Sev Puri scores sixty. The taste matches, but twenty-seven minutes is slower than the alternatives. A student can see the trade-off or sort by cheapest instead. These weights are configurable design choices. Sixty points doesn’t mean a sixty percent chance of liking the meal.

## 10 • Four people • 3:25

Now take four budgets. We ran these exact requirements through the optimizer. It protects the least satisfied diner first. Protein is a preference here, so the second diner gets idli even though it’s modest in protein. Everyone stays within their cap. The same meals cost ₹54 more separately, including the difference in discounts.

## 11 • Campus trust • 3:51

What if the best answer earns no order at all? When a prepaid main fits during the serving window, we recommend the mess. Otherwise we show the extra cost of delivery. We’d track whether honest advice earns another visit, alongside any lost orders.

## 12 • Memory • 4:11

Students can choose what the app remembers. Recent simulated orders can reduce repetition. Dish votes and cuisine choices move the preference score within strict bounds. A student can reset that memory without erasing a dietary rule. This is inspectable arithmetic, and its effect on satisfaction still needs testing.

## 13 • Architecture • 4:34

Next.js keeps provider credentials out of the browser. FastAPI validates intent before the pricing and ranking steps. Local rules keep the assistant available if Gemini fails. Our demo uses synthetic fixtures and SQLite. Shared durable account storage and hosted identity checks are still prerequisites for a broader pilot.

## 14 • Why Swiggy • 4:57

Swiggy could put this choice inside restaurant discovery. With authorization, current menus, delivery estimates and eligible offers could feed the quote. The selected basket could then pass to existing checkout. We have no live Swiggy integration. The business question is whether helping students choose generates incremental orders.

## 15 • Economics • 5:20

Assume five hundred monthly active students request three thousand recommendations. Moving conversion from twenty to twenty-five percent would add one hundred and fifty orders. At ₹180 each, that’s ₹27,000 of monthly gross order value. A hundred identical campuses would imply ₹27 lakh. These are assumptions. We’d deduct delivery, incentives, inference and other variable costs from partner fees to assess contribution.

## 16 • Pilot • 5:50

Our ask is one campus and a controlled trial. Start with decision time and adherence. Then recruit five to ten authorized restaurants. Before expansion, compare conversion and retention with a control, including students who picked the mess. A faster choice cannot justify an unsafe recommendation or persistently negative contribution.

## 17 • Evidence • 6:13

The local demo covers three synthetic campuses, twenty fictional restaurants and two hundred dishes. The dashboard separates synthetic examples from recorded prototype events. We ran 167 passing tests across frontend and backend, with three database tests skipped. That verifies software behavior. Only a campus trial can establish demand.

## 18 • Close • 6:36

Picture that student again. It’s still nine o’clock. She knows what she can eat, what it will cost and whether the mess already has her covered. That’s the decision we want to make easier. Swiggy delivers food. WhatToEat delivers clarity. Less scrolling. More eating.
