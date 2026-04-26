import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.schemas import QueryRequest
from app.services.retrieval import retrieve_relevant_chunks
from app.services.generation import generate_streamed_answer

router = APIRouter(prefix="/query", tags=["query"])


@router.post("/stream")
async def query_stream(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    chunks = await retrieve_relevant_chunks(
        question=request.question,
        top_k=request.top_k,
        db=db
    )

    async def event_generator():
        sources_data = [c.model_dump() for c in chunks]
        yield f"event: sources\ndata: {json.dumps(sources_data)}\n\n"

        async for token in generate_streamed_answer(request.question, chunks):
            yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"

        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )

