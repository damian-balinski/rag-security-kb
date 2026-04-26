import httpx
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db import Document, Chunk
from app.config import settings

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.chunk_size,
    chunk_overlap=settings.chunk_overlap,
    separators=["\n\n", "\n", ". ", " ", ""]
)

embedder = OpenAIEmbeddings(
    model=settings.embedding_model,
    openai_api_key=settings.openai_api_key
)


async def fetch_content(url: str) -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text


async def ingest_document(
    url: str,
    title: str,
    source_type: str,
    db: AsyncSession
) -> tuple[int, int]:
    raw_content = await fetch_content(url)

    document = Document(
        title=title,
        source_url=url,
        source_type=source_type,
        raw_content=raw_content
    )
    db.add(document)
    await db.flush()

    chunks_text = text_splitter.split_text(raw_content)

    embeddings = await embedder.aembed_documents(chunks_text)

    chunk_objects = [
        Chunk(
            document_id=document.id,
            content=text,
            chunk_index=i,
            embedding=embedding
        )
        for i, (text, embedding) in enumerate(zip(chunks_text, embeddings))
    ]
    db.add_all(chunk_objects)
    await db.commit()

    return document.id, len(chunk_objects)