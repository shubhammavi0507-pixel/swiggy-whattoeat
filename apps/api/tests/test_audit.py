"""Independent price reconciliation and hard-limit checks on the full demo menu."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations_with_replacement

from app.catalogue.fixtures import fixtures
from app.catalogue.pricing import basket_quote
from app.catalogue.routes import stores
from app.recommendations.engine import rank
from app.recommendations.models import Preference

now = datetime(2026, 12, 22, tzinfo=UTC)


def test_every_single_and_two_serving_bill() -> None:
    data = fixtures()
    checked = 0
    for restaurant in data.restaurants:
        dishes = [d for d in data.dishes if d.restaurant_id == restaurant.id]
        rule = next(r for r in data.pricing_rules if r.id == restaurant.rule_id)
        for size in (1, 2):
            for meal in combinations_with_replacement(dishes, size):
                bill = basket_quote(
                    [(d, 1) for d in meal], restaurant, rule, data.coupons, now
                )
                subtotal = sum(d.price_paise for d in meal)
                # Published fixture policy, independent of the production coupon selector.
                discount = (
                    2000 if subtotal >= 13000 else 1000 if subtotal >= 8000 else 0
                )
                net = subtotal - discount
                tax = int(
                    (Decimal(net) * Decimal("0.05")).quantize(
                        Decimal(1), rounding=ROUND_HALF_UP
                    )
                )
                fees = (
                    sum(d.packaging_paise for d in meal)
                    + restaurant.delivery_paise
                    + 300
                )
                assert bill.discount_paise == discount and bill.tax_paise == tax
                assert bill.total_paise == net + tax + fees
                checked += 1
    assert checked == 1300


def test_all_campuses_diet_and_cap_matrix() -> None:
    data = fixtures()
    dishes = {d.id: d for d in data.dishes}
    for campus in data.campuses:
        available = stores(data, campus.id)
        for diet, allowed in [
            ("vegetarian", {"vegan", "vegetarian"}),
            ("vegan", {"vegan"}),
            ("non-vegetarian", {"non-vegetarian"}),
        ]:
            for cap in (0, 1, 6000, 9999, 15000, 20000):
                p = Preference.model_validate(
                    {"budget": cap, "diet": diet, "minutes": 30}
                )
                result = rank(data, available, [p], now)
                for match in result.matches:
                    assert match.quote.total_paise <= cap
                    assert match.eta_minutes <= 30
                    assert all(
                        dishes[i].diet in allowed
                        and dishes[i].restaurant_id in available
                        for i in match.dish_ids
                    )
                if cap <= 1:
                    assert not result.matches
