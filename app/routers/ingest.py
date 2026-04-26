from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.schemas import IngestRequest, IngestResponse
from app.services.ingestion import ingest_document

router = APIRouter(prefix="/ingest", tags=["ingestion"])


@router.post("/", response_model=IngestResponse, status_code=201)
async def ingest(
    request: IngestRequest,
    db: AsyncSession = Depends(get_db)
):
    try:
        doc_id, chunks_count = await ingest_document(
            url=str(request.url),
            title=request.title,
            source_type=request.source_type,
            db=db
        )
        return IngestResponse(
            document_id=doc_id,
            chunks_created=chunks_count,
            message=f"Successfully ingested '{request.title}' into {chunks_count} chunks."
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")