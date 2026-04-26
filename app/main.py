from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import engine, get_db
from app.models.schemas import QueryRequest
from app.services.retrieval import retrieve_relevant_chunks
from app.routers import ingest


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    yield
    await engine.dispose()


app = FastAPI(
    title="RAG Security Knowledge Base",
    description="Cybersecurity document QA system with semantic search",
    version="0.1.0",
    lifespan=lifespan
)

app.include_router(ingest.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/test-retrieval")
async def test_retrieval(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    chunks = await retrieve_relevant_chunks(
        question=request.question,
        top_k=request.top_k,
        db=db
    )
    return {"chunks_found": len(chunks), "results": chunks}