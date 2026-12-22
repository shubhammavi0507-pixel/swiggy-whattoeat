from collections.abc import Sequence
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Diet = Literal["vegan", "vegetarian", "non-vegetarian"]
Taste = Literal["mild", "tangy", "spicy", "sweet", "savoury", "smoky", "creamy"]
Label = Annotated[str, Field(min_length=1, max_length=120)]
Paise = Annotated[int, Field(ge=0, le=10_000_000)]


class Row(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)
    id: UUID
    synthetic: Literal[True] = True


class Campus(Row):
    name: Label
    city: Label
    timezone: Literal["Asia/Kolkata"] = "Asia/Kolkata"


class Rule(Row):
    platform_paise: Paise = 0
    version: Label
    tax_bps: int = Field(ge=0, le=10000)


class Restaurant(Row):
    rating_tenths: int | None = Field(default=None, ge=0, le=50)
    name: Label
    campus_id: UUID
    rule_id: UUID
    cuisine: Label
    delivery_paise: Paise
    active: bool = True


class Food(Row):
    name: Label
    diet: Diet
    allergens: list[Label] | None = None


class Dish(Food):
    restaurant_id: UUID
    cuisine: Label
    tastes: list[Taste] = Field(min_length=1)
    portion: Literal["low", "medium", "high"]
    grams: int = Field(gt=0, le=2000)
    kcal: int = Field(gt=0, le=5000)
    protein_g: int = Field(ge=0)
    price_paise: Paise = Field(gt=0)
    packaging_paise: Paise
    eta_minutes: int = Field(gt=0, le=180)
    stock: int = Field(ge=0)
    version: int = Field(default=1, gt=0)

    @model_validator(mode="after")
    def nutrients(self) -> Self:
        if self.protein_g > self.grams or self.protein_g * 4 > self.kcal:
            raise ValueError("Impossible protein estimate")
        return self


class Coupon(Row):
    restaurant_id: UUID
    code: Label
    minimum_paise: Paise
    discount_paise: Paise = Field(gt=0)
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def interval(self) -> Self:
        if self.starts_at >= self.ends_at:
            raise ValueError("Invalid coupon interval")
        return self


class Window(Row):
    campus_id: UUID
    weekday: int = Field(ge=1, le=7)
    meal: Literal["breakfast", "lunch", "dinner"]
    start_minute: int = Field(ge=0, lt=1440)
    end_minute: int = Field(gt=0, le=1440)


class Item(Food):
    window_id: UUID
    verified: bool = True
    included: bool = True


class Catalogue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    campuses: list[Campus]
    pricing_rules: list[Rule]
    restaurants: list[Restaurant]
    dishes: list[Dish]
    coupons: list[Coupon]
    mess_windows: list[Window]
    mess_items: list[Item]

    @model_validator(mode="after")
    def relations(self) -> Self:
        def keys(rows: Sequence[Row]) -> set[UUID]:
            ids = {r.id for r in rows}
            if len(ids) != len(rows):
                raise ValueError("Repeated ID")
            return ids

        campuses = keys(self.campuses)
        rules = keys(self.pricing_rules)
        restaurants = keys(self.restaurants)
        windows = keys(self.mess_windows)
        keys(self.dishes)
        keys(self.coupons)
        keys(self.mess_items)
        if (
            any(
                r.campus_id not in campuses or r.rule_id not in rules
                for r in self.restaurants
            )
            or any(d.restaurant_id not in restaurants for d in self.dishes)
            or any(c.restaurant_id not in restaurants for c in self.coupons)
            or any(
                w.campus_id not in campuses or w.start_minute >= w.end_minute
                for w in self.mess_windows
            )
            or any(i.window_id not in windows for i in self.mess_items)
        ):
            raise ValueError("Invalid catalogue reference or window")
        return self
