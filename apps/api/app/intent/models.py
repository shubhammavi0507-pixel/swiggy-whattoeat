from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


RequestText = Annotated[
    str,
    Field(min_length=1, max_length=500, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]+$"),
]


class IntentRequest(Strict):
    text: RequestText


Term = Annotated[str, Field(min_length=1, max_length=60)]
Diet = Literal["vegetarian", "vegan", "non-vegetarian", "jain"]
Hunger = Literal["low", "medium", "high"]
Taste = Literal[
    "spicy",
    "mild",
    "sweet",
    "tangy",
    "salty",
    "savoury",
    "smoky",
    "creamy",
    "sour",
    "comfort",
    "light",
]
Meal = Literal["breakfast", "lunch", "dinner", "snack", "dessert"]
Nutrition = Literal[
    "high_protein",
    "low_calorie",
    "low_carb",
    "low_fat",
    "high_fibre",
    "low_sugar",
    "low_sodium",
    "healthy",
]


class HardConstraints(Strict):
    budget_paise: int | None = Field(default=None, ge=0, le=10000000)
    budget_scope: Literal["total", "per_person"] | None = None
    diet: Diet | None = None
    excluded_foods: list[Term] = Field(default_factory=list)
    allergens: list[Term] = Field(default_factory=list)
    max_delivery_minutes: int | None = Field(default=None, ge=1, le=180)
    group_size: int | None = Field(default=None, ge=1, le=100)


class SoftPreferences(Strict):
    tastes: list[Taste] = Field(default_factory=list)
    hunger: Hunger | None = None
    meal_type: Meal | None = None
    cuisines: list[Term] = Field(default_factory=list)
    nutrition: list[Nutrition] = Field(default_factory=list)
    foods: list[Term] = Field(default_factory=list)


class Intent(Strict):
    hard_constraints: HardConstraints
    soft_preferences: SoftPreferences
    clarification_question: str | None = None
    source: Literal["local", "gemini"] = "local"
    fallback_reason: (
        Literal[
            "unconfigured",
            "timeout",
            "rate_limited",
            "unavailable",
            "invalid_response",
            "unsafe_input",
        ]
        | None
    ) = None


class Evidence(Strict):
    field: Literal[
        "budget",
        "diet",
        "taste",
        "hunger",
        "meal_type",
        "excluded_food",
        "allergen",
        "delivery_time",
        "group_size",
        "cuisine",
        "nutrition",
        "food",
    ]
    span: str = Field(min_length=1, max_length=100)


class Extraction(Strict):
    facts: list[Evidence] = Field(max_length=40)
