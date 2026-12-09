
"""Request and response schemas for webcam endpoints."""

from typing import Union

from pydantic import BaseModel, Field, model_validator


class WebcamStartRequest(BaseModel):
    source: Union[int, str] = 0
    low: int = Field(default=100, ge=0, le=255)
    high: int = Field(default=200, ge=0, le=255)
    blur_kernel: int = Field(default=5, ge=1)

    @model_validator(mode="after")
    def validate_settings(self):
        if self.blur_kernel % 2 == 0:
            raise ValueError("blur_kernel must be an odd number.")

        return self
