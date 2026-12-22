from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ..catalogue.models import Diet, Taste
from ..catalogue.pricing import Quote
from ..intent.models import Intent, RequestText, SoftPreferences, Term


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Preference(Input):
    diet: Literal["any", "vegetarian", "non-vegetarian", "vegan"] = "any"
    budget: int | None = Field(default=None, ge=0, le=10000000, strict=True)
    minutes: int | None = Field(default=None, ge=1, le=180, strict=True)
    mood: Literal["", "Spicy", "Comfort", "Light", "Sweet"] = ""
    hunger: Literal["", "low", "medium", "high"] = ""
    allergens: list[Term] = Field(default_factory=list, max_length=40)
    excluded_foods: list[Term] = Field(default_factory=list, max_length=40)
    soft: SoftPreferences | None = None
    term: str = Field(default="", max_length=80)


class Request(Input):
    campus_id: UUID
    people: list[Preference] = Field(min_length=1, max_length=6)


class Match(BaseModel):
    dish_id: UUID
    score: int
    points: dict[str, int]
    shares: list[int]
    quote: Quote

    dish_ids: list[UUID]
    names: list[str]
    eta_minutes: int
    reasons: list[str]
    normalized: dict[str, float]
    rating_tenths: int | None


Mode = Literal["auto", "single", "combo"]


class FoodMemory(Input):
    cuisines: dict[Term, Annotated[int, Field(strict=True, ge=0, le=100)]] = Field(
        default_factory=dict, max_length=40
    )
    disliked: list[Term] = Field(default_factory=list, max_length=20)
    feedback: dict[UUID, Annotated[int, Field(strict=True, ge=-1, le=1)]] = Field(
        default_factory=dict, max_length=50
    )


class MenuEntry(Input):
    window_id: UUID
    name: Term
    diet: Diet
    included: bool = Field(strict=True)
    checked: bool = Field(strict=True)
    cuisine: Term | None = None
    taste: Taste | None = None
    portion: Literal["low", "medium", "high"] | None = None
    ingredients: list[Term] = Field(default_factory=list, max_length=15)


class Comparison(Input):
    window_id: UUID | None = None
    dish: str | None = None
    active: bool
    personal: bool
    status: Literal["mess", "alternative", "unknown", "planned"]
    reason: str
    additional_paise: int | None = None


class Search(Input):
    memory: FoodMemory | None = None
    entry: MenuEntry | None = None
    campus_id: UUID
    preferences: Preference = Field(default_factory=Preference)
    text: RequestText | None = None
    mode: Mode = "auto"
    recent_ids: list[UUID] = Field(default_factory=list, max_length=20)
    seed: int = Field(default=0, strict=True, ge=0, le=2147483647)


class Refinement(Search):
    previous: Preference


class CompareRequest(Search):
    window_id: UUID


class Decision(BaseModel):
    mess: Comparison | None = None
    matches: list[Match] = Field(default_factory=list)
    preferences: Preference
    intent: Intent | None = None
    limitation: str | None = None
    alternatives: list[str] = Field(default_factory=list)
    minimum_paise: int | None = None
