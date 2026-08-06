from typing import Literal

from pydantic import BaseModel, Field


class PageExtraction(BaseModel):
    page_number: int = Field(
        ...,
        ge=1,
        description="Numéro de la page, en commençant à 1.",
    )
    text: str
    characters: int = Field(..., ge=0)


class DocumentExtractionResponse(BaseModel):
    filename: str
    content_type: str
    pages: int = Field(..., ge=1)
    characters: int = Field(..., ge=0)
    method: Literal["native_pdf", "ocr_required"]
    text: str
    page_details: list[PageExtraction]