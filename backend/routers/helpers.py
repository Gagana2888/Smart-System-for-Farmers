"""Shared request parsing and validation helpers for backend routers."""

import json
from typing import Optional, Tuple, Type, TypeVar
from pydantic import BaseModel, ValidationError
from starlette.requests import Request
from starlette.responses import JSONResponse

T = TypeVar("T", bound=BaseModel)


async def parse_json_body(
    request: Request, schema: Type[T]
) -> Tuple[Optional[T], Optional[JSONResponse]]:
    """Parse a JSON request body and validate it against a Pydantic model."""
    try:
        raw = await request.json()
    except (json.JSONDecodeError, ValueError):
        return None, JSONResponse(
            {"success": False, "message": "Invalid JSON request body."},
            status_code=400,
        )

    try:
        return schema.model_validate(raw), None
    except ValidationError as exc:
        return None, JSONResponse(
            {"success": False, "message": "Validation error", "errors": [str(exc)]},
            status_code=422,
        )
