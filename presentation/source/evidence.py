"""Recompute the three picks and the over-budget counterexample offline."""

import asyncio
import json
from datetime import UTC, datetime

from app.catalogue.fixtures import fixtures
from app.catalogue.pricing import quote
from app.recommendations.models import Search
from app.recommendations.routes import decide

data = fixtures()
assert (len(data.campuses), len(data.restaurants), len(data.dishes)) == (3, 20, 200)
campus = next(c for c in data.campuses if c.city == "Bengaluru")
request = Search(campus_id=campus.id, text="₹100 tak spicy veg khana chahiye")
result = asyncio.run(decide(request, data, None)).data
picks = [
    m.model_dump(mode="json", exclude={"quote": {"expires_at"}}) for m in result.matches
]
assert [(m.score, m.quote.total_paise) for m in result.matches] == [
    (60, 6650),
    (59, 7575),
    (57, 8750),
]
for store in data.restaurants:
    if store.campus_id != campus.id:
        continue
    for dish in data.dishes:
        if dish.restaurant_id == store.id and dish.name == "Mushroom Roll":
            rule = next(r for r in data.pricing_rules if r.id == store.rule_id)
            bill = quote(
                dish, store, rule, data.coupons, datetime(2026, 12, 22, tzinfo=UTC)
            )
assert bill.total_paise == 10200
print(
    json.dumps(
        {
            "intent": result.intent.model_dump(mode="json"),
            "picks": picks,
            "mushroom_roll": bill.model_dump(mode="json"),
        },
        indent=2,
    )
)
