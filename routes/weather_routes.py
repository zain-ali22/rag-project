from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator
from ingestion.weather_mcp import _get_current_weather_impl, _get_weather_forecast_impl

router = APIRouter(prefix="/weather", tags=["Weather"])


class LocationRequest(BaseModel):
    location: str
    
    @field_validator('location')
    @classmethod
    def validate_location(cls, v):
        v = v.strip()
        if len(v) < 3:
            raise ValueError('Location name must be at least 3 characters long')
        if not any(c.isalpha() for c in v):
            raise ValueError('Location must contain at least one letter')
        # Only allow letters, spaces, and hyphens (for place names like "New York")
        if not all(c.isalpha() or c.isspace() or c == '-' for c in v):
            raise ValueError('Location can only contain letters, spaces, and hyphens')
        return v


class ForecastRequest(BaseModel):
    location: str
    days: int = 3
    
    @field_validator('location')
    @classmethod
    def validate_location(cls, v):
        if not v or len(v.strip()) < 2:
            raise ValueError('Location must be at least 2 characters long')
        if not any(c.isalpha() for c in v):
            raise ValueError('Location must contain at least one letter')
        return v.strip()
    
    @field_validator('days')
    @classmethod
    def validate_days(cls, v):
        if v < 1 or v > 3:
            raise ValueError('Days must be between 1 and 3')
        return v

@router.post("/current")
async def current_weather_endpoint(request: LocationRequest):
    """Get current weather for a city via REST API"""
    result = await _get_current_weather_impl(request.location)
    if result.startswith("Error"):
        raise HTTPException(status_code=400, detail=result)
    return {
        "success": True,
        "location": request.location,
        "data": result
    }


@router.post("/forecast")
async def forecast_weather_endpoint(request: ForecastRequest):
    """Get weather forecast for a city via REST API"""
    result = await _get_weather_forecast_impl(request.location, request.days)
    if result.startswith("Error"):
        raise HTTPException(status_code=400, detail=result)
    return {
        "success": True,
        "location": request.location,
        "days": request.days,
        "data": result
    }


