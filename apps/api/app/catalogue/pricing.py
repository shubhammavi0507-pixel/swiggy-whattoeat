from datetime import datetime, timedelta
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, StrictInt

from .models import Coupon, Dish, Restaurant, Rule


class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subtotal_paise: StrictInt
    packaging_paise: StrictInt
    delivery_paise: StrictInt
    platform_paise: StrictInt
    discount_paise: StrictInt
    tax_paise: StrictInt
    total_paise: StrictInt
    coupon_id: UUID | None
    policy_version: str
    expires_at: AwareDatetime


def quote(
    dish: Dish, store: Restaurant, rule: Rule, coupons: list[Coupon], now: datetime
) -> Quote:
    return basket_quote([(dish, 1)], store, rule, coupons, now)


def tax_on(net: int, rule: Rule) -> int:
    return (net * rule.tax_bps + 5000) // 10000


def basket_quote(
    lines: list[tuple[Dish, int]],
    store: Restaurant,
    rule: Rule,
    coupons: list[Coupon],
    now: datetime,
) -> Quote:
    if (
        not lines
        or any(store.id != d.restaurant_id or n <= 0 for d, n in lines)
        or rule.id != store.rule_id
    ):
        raise ValueError("Mismatched restaurant or pricing policy")
    subtotal = sum(d.price_paise * n for d, n in lines)
    packaging = sum(d.packaging_paise * n for d, n in lines)
    eligible = [
        c
        for c in coupons
        if c.restaurant_id == store.id
        and c.starts_at <= now < c.ends_at
        and c.minimum_paise <= subtotal
    ]
    best = min(
        eligible, key=lambda c: (-min(c.discount_paise, subtotal), c.id), default=None
    )
    discount = min(best.discount_paise, subtotal) if best else 0
    net = subtotal - discount
    tax = tax_on(net, rule)
    expiry = now + timedelta(minutes=5)
    return Quote(
        subtotal_paise=subtotal,
        packaging_paise=packaging,
        delivery_paise=store.delivery_paise,
        platform_paise=rule.platform_paise,
        discount_paise=discount,
        tax_paise=tax,
        total_paise=net + packaging + store.delivery_paise + rule.platform_paise + tax,
        coupon_id=best.id if best else None,
        policy_version=rule.version,
        expires_at=min(expiry, best.ends_at) if best else expiry,
    )
