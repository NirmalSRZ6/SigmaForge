from typing import Literal

from pydantic import BaseModel


class Health(BaseModel):
    status: Literal["healthy", "degraded"]
    backend: Literal["connected"]
    database: Literal["connected", "unavailable"]
    version: str
