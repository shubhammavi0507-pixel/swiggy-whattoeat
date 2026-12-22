"""Run with PYTHONPATH=apps/api apps/api/.venv/bin/python presentation/source/group.py"""

from datetime import UTC, datetime

from app.catalogue.fixtures import fixtures
from app.groups.optimizer import optimize
from app.recommendations.models import Preference

data = fixtures()
members = [
    Preference(budget=10000, diet="vegetarian"),
    Preference(budget=15000, soft={"nutrition": ["high_protein"]}),
    Preference(budget=12000, soft={"tastes": ["spicy"]}),
    Preference(budget=8000, excluded_foods=["pizza"]),
]
campus = next(c for c in data.campuses if c.city == "Bengaluru")
plan = optimize(data, campus.id, members, datetime(2026, 12, 22, 14, tzinfo=UTC))
assert plan and sum(m.total for m in plan.meals) == plan.quote.total_paise
print(plan.model_dump_json(indent=2))
