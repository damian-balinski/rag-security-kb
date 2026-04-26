from pydantic import BaseModel, HttpUrl, field_validator
from typing import Literal


class IngestRequest(BaseModel):
    url: HttpUrl
    source_type: Literal["cve", "article", "alert", "report"]
    title: str

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()


class IngestResponse(BaseModel):
    document_id: int
    chunks_created: int
    message: str


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5

    @field_validator("question")
    @classmethod
    def question_not_empty(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Question too short")
        return v.strip()


class ChunkResult(BaseModel):
    content: str
    source_title: str
    source_url: str
    similarity_score: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[ChunkResult]