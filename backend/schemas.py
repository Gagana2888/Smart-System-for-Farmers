"""Pydantic schemas for backend API requests and responses."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class _TrimmedBaseModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class WeatherQueryRequest(_TrimmedBaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    language: str = Field(default="English", max_length=40)
    include_audio: bool = True


class CropRecommendRequest(_TrimmedBaseModel):
    city: str = Field(default="", max_length=120)
    state: str = Field(default="", max_length=120)
    soil_type: str = Field(..., min_length=1, max_length=60)
    season: str = Field(default="", max_length=40)
    mode: str = Field(default="advanced", max_length=20)
    N: Optional[float] = Field(default=None, ge=0.0, le=140.0)
    P: Optional[float] = Field(default=None, ge=0.0, le=145.0)
    K: Optional[float] = Field(default=None, ge=0.0, le=205.0)
    ph: Optional[float] = Field(default=None, ge=3.5, le=10.0)
    temperature: Optional[float] = Field(default=None, ge=-10.0, le=60.0)
    humidity: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rainfall: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    language: str = Field(default="English", max_length=40)
    include_audio: bool = True

    @model_validator(mode="after")
    def _validate_weather_source(self):
        has_manual = all(
            v is not None for v in (self.temperature, self.humidity, self.rainfall)
        )
        if not self.city and not self.state and not has_manual:
            raise ValueError(
                "Provide a city/state or manual temperature, humidity, and rainfall."
            )
        return self


class SchemeSearchRequest(_TrimmedBaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    language: str = Field(default="English", max_length=40)
    include_audio: bool = True


class AdvisoryRequest(_TrimmedBaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    language: str = Field(default="English", max_length=40)
    include_audio: bool = True


class VisionAnalyzeRequest(_TrimmedBaseModel):
    image_base64: str = Field(default="", max_length=7_000_000)
    query: str = Field(default="", max_length=2000)
    language: str = Field(default="English", max_length=40)
    include_audio: bool = True

    @model_validator(mode="after")
    def _require_query_or_image(self):
        if not self.image_base64 and not self.query:
            raise ValueError("Provide a camera image snapshot or a spoken/typed question.")
        return self


class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    audio_filename: Optional[str] = None
    audio_url: Optional[str] = None
    errors: Optional[List[str]] = None
