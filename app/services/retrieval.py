from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_openai import OpenAIEmbeddings
from app.models.db import Chunk, Document
from app.models.schemas import ChunkResult
from app.config import settings

embedder = OpenAIEmbeddings(
    model=settings.embedding_model,
    openai_api_key=settings.openai_api_key
)


async def retrieve_relevant_chunks(
    question: str,
    top_k: int,
    db: AsyncSession
) -> list[ChunkResult]:
    query_embedding = await embedder.aembed_query(question)

    stmt = (
        select(
            Chunk.content,
            Document.title,
            Document.source_url,
            (1 - Chunk.embedding.cosine_distance(query_embedding)).label("similarity")
        )
        .join(Document, Chunk.document_id == Document.id)
        .order_by(Chunk.embedding.cosine_distance(query_embedding))
        .limit(top_k)
    )

    result = await db.execute(stmt)
    rows = result.all()

    return [
        ChunkResult(
            content=row.content,
            source_title=row.title,
            source_url=row.source_url,
            similarity_score=round(float(row.similarity), 4)
        )
        for row in rows
    ]