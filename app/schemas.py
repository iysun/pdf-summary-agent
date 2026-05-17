from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class KeyInfo(BaseModel):
    title: str | None = None
    topics: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    entities: dict[str, list[str]] = Field(default_factory=dict)
    dates: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)


class DocumentCreateResponse(BaseModel):
    id: int
    filename: str
    status: str
    message: str


class DocumentResponse(BaseModel):
    id: int
    filename: str
    status: str
    summary: str | None = None
    key_info: KeyInfo | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentListItem(BaseModel):
    id: int
    filename: str
    status: str
    summary_preview: str | None = None
    created_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentListItem]
    total: int


class AgentExtractionResult(BaseModel):
    summary: str
    key_info: KeyInfo

    @classmethod
    def from_openai_json(cls, data: dict[str, Any]) -> "AgentExtractionResult":
        key_info_raw = data.get("key_info") or {}
        return cls(
            summary=data.get("summary", ""),
            key_info=KeyInfo.model_validate(key_info_raw),
        )
