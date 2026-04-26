from typing import AsyncGenerator
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from app.models.schemas import ChunkResult
from app.config import settings

llm = ChatOpenAI(
    model=settings.llm_model,
    openai_api_key=settings.openai_api_key,
    streaming=True,
    temperature=0
)

RAG_PROMPT = ChatPromptTemplate.from_template(
    "You are a cybersecurity analyst assistant. Answer the question based ONLY on the provided context.\n"
    "If the context doesn't contain enough information, say so clearly.\n"
    "Never fabricate information not present in the context.\n\n"
    "Context:\n{context}\n\n"
    "Question: {question}\n\n"
    "Answer:"
)

chain = RAG_PROMPT | llm | StrOutputParser()

def format_context(chunks: list[ChunkResult]) -> str:
    return "\n\n---\n\n".join(
        f"Source: {c.source_title}\n{c.content}"
        for c in chunks
    )

async def generate_streamed_answer(
    question: str,
    chunks: list[ChunkResult]
) -> AsyncGenerator[str, None]:
    context = format_context(chunks)
    async for token in chain.astream({"context": context, "question": question}):
        yield token