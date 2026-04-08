from pydantic import BaseModel, Field
from typing import List, Optional

class Vector3(BaseModel):
    x: float
    y: float
    z: float

class Asset(BaseModel):
    id: str
    type: str  # e.g., "thorny_bush", "glowing_candle"
    category: str # "shadow" or "light"
    position: Vector3
    scale: Vector3

class SharedState(BaseModel):
    assets: List[Asset] = []
    blendshape: str = Field(default="serene", description="Avatar facial expression")
    environment: str = Field(default="sky", description="Background environment")
    active_tool: Optional[str] = Field(default=None, description="Currently active divine tool")
