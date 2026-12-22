from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/health", tags=["health"])


class Status(BaseModel):
    status: Literal["ok"]


class Health(BaseModel):
    request_id: UUID = Field(default_factory=uuid4)
    data: Status
    demo_data: Literal[True]
    simulated: Literal[True]


@router.get("/live")
def live() -> Health:
    return Health(data=Status(status="ok"), demo_data=True, simulated=True)
