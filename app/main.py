from fastapi import FastAPI

app = FastAPI(title="RAG Security Knowledge Base")

@app.get("/health")
async def health():
    return {"status": "ok"}