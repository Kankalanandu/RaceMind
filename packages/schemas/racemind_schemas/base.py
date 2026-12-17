from typing import Dict, Optional
from pydantic import BaseModel, Field, ConfigDict

class BaseRaceMindModel(BaseModel):
    """Base schema for all RaceMind models."""
    model_config = ConfigDict(from_attributes=True)

class HealthResponse(BaseRaceMindModel):
    """Schema for health check response."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Service version")
    components: Optional[Dict[str, str]] = Field(default=None, description="Component health statuses")
    environment: Optional[str] = Field(default=None, description="Current deployment environment")

