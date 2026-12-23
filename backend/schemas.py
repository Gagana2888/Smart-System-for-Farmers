"""Pydantic schemas for backend API requests and responses."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class WeatherQueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str = "English"
    include_audio: bool = True


class CropRecommendRequest(BaseModel):
    city: str = Field(..., min_length=1)
    soil_type: str
    N: float = Field(..., ge=0.0, le=140.0)
    P: float = Field(..., ge=0.0, le=145.0)
    K: float = Field(..., ge=0.0, le=205.0)
    ph: float = Field(..., ge=3.5, le=10.0)
    language: str = "English"
    include_audio: bool = True


class SchemeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str = "English"
    include_audio: bool = True


class AdvisoryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str = "English"
    include_audio: bool = True


class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    audio_filename: Optional[str] = None
    audio_url: Optional[str] = None
    errors: Optional[List[str]] = None
