from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from ..recommendations.models import Input, Preference
from .optimizer import Portion, Proposal


class Start(Input):
    campus_id: UUID
    name: str = Field(min_length=1, max_length=32, pattern=r"^[^\x00-\x1f]+$")


class Join(Start):
    code: str = Field(pattern=r"^[A-Za-z2-9]{12}$")


class Revision(Input):
    revision: int = Field(gt=0, strict=True)


class Requirements(Preference):
    budget: int = Field(ge=0, le=10000000, strict=True)


class Submission(Revision):
    preferences: Requirements


class Preview(Input):
    campus_id: UUID
    people: list[Requirements] = Field(min_length=2, max_length=6)


class Member(BaseModel):
    identity: str
    name: str
    preferences: Requirements | None = None


class Room(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    campus_id: UUID
    expires_at: datetime
    revision: int = 1
    members: list[Member]
    proposal: Proposal | None = None
    conflict: bool = False


class Roster(BaseModel):
    name: str
    ready: bool
    dish: str | None


class Summary(BaseModel):
    restaurant: str
    lowest: int
    combined: int
    savings: int
    separate: int
    total: int
    delivery: int
    eta_minutes: int
    expires_at: datetime
    own: Portion


class GroupView(BaseModel):
    id: UUID
    campus_id: UUID
    revision: int
    expires_at: datetime
    code: str | None = None
    position: int
    members: list[Roster]
    preferences: Requirements | None
    conflict: bool
    result: Summary | None
