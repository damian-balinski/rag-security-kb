
# RAG Security Knowledge Base

Built as a learning project to explore RAG architecture and vector search.  
The system ingests public cybersecurity documents (CVE feeds, CISA advisories, security blogs),
stores them as vector embeddings in PostgreSQL with pgvector, and answers natural language questions
with source-cited responses streamed token by token via Server-Sent Events.
Built with FastAPI, LangChain, and Docker Compose.


## System Architecture

```mermaid
flowchart TD
    subgraph Sources["Data Sources"]
        S1[NIST NVD CVE Feed]
        S2[CISA Advisories]
        S3[Krebs on Security RSS]
        S4[SANS ISC RSS]
    end

    subgraph Ingestion["Ingestion Pipeline · POST /ingest/"]
        I1["Fetch raw content · httpx AsyncClient"]
        I2["Split into chunks · RecursiveCharacterTextSplitter · chunk_size=512 overlap=64"]
        I3["Generate embeddings · text-embedding-3-small · batch API call"]
        I4["Store Document + Chunks · SQLAlchemy async ORM"]
    end

    subgraph DB["PostgreSQL + pgvector"]
        D1[("documents table")]
        D2[("chunks + embeddings · vector 1536 dims")]
        D1 --> D2
    end

    subgraph Query["Query Pipeline · POST /query/stream"]
        Q1["User question · REST API"]
        Q2["Embed question · text-embedding-3-small"]
        Q3["Similarity search · pgvector cosine distance · ivfflat index"]
        Q4[Top-K chunks retrieved]
        Q5["Build RAG prompt · LangChain LCEL chain"]
        Q6["Stream tokens · GPT-4o-mini · temperature=0"]
    end

    subgraph Stream["SSE Response"]
        R1["event: sources · retrieved chunks + scores"]
        R2["event: token · one token at a time"]
        R3["event: done"]
    end

    Sources --> I1
    I1 --> I2 --> I3 --> I4
    I4 --> D1
    I4 --> D2

    Q1 --> Q2 --> Q3
    D2 -->|vector search| Q3
    Q3 --> Q4 --> Q5 --> Q6
    Q6 --> R1
    Q6 --> R2
    Q6 --> R3
```

## Tech Stack

| Tool | Role |
|---|---|
| **FastAPI** | Async REST API + SSE streaming |
| **LangChain** | RAG chain, text splitting, embeddings |
| **PostgreSQL + pgvector** | Vector storage and similarity search |
| **SQLAlchemy 2.0 async** | ORM with async session management |
| **Alembic** | Database schema migrations |
| **Pydantic v2** | Request/response validation |
| **OpenAI API** | Embeddings (`text-embedding-3-small`) + LLM (`gpt-4o-mini`) |
| **Docker Compose** | Containerized local environment |

## Project Structure

```
rag-security-kb/
├── app/
│   ├── db/
│   │   ├── session.py        # Async SQLAlchemy session factory
│   │   └── vector_store.py   # pgvector similarity search helpers
│   ├── models/
│   │   ├── db.py             # SQLAlchemy models (Document, Chunk)
│   │   └── schemas.py        # Pydantic request/response schemas
│   ├── routers/
│   │   ├── ingest.py         # POST /ingest/
│   │   └── query.py          # POST /query/stream (SSE)
│   ├── services/
│   │   ├── generation.py     # LangChain RAG + streaming
│   │   ├── ingestion.py      # ETL: fetch → chunk → embed → store
│   │   └── retrieval.py      # pgvector similarity search
│   ├── config.py             # Pydantic BaseSettings
│   └── main.py               # FastAPI entry point with lifespan
├── alembic/
│   ├── versions/
│   │   └── 001_initial.py    # Creates tables + ivfflat index
│   ├── env.py                # Alembic async migration environment
│   └── script.py.mako        # Migration script template
├── alembic.ini               # Alembic configuration
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Quick Start

**Prerequisites:** Docker Desktop, OpenAI API key.

```bash
# 1. Clone the repository
git clone https://github.com/damian-balinski/rag-security-kb.git
cd rag-security-kb

# 2. Set up environment variables
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Start containers
docker compose up --build

# 4. Apply database migrations (new terminal)
docker compose exec app alembic upgrade head

# 5. Open API docs http://localhost:8000/docs
```

## API Endpoints

### `POST /ingest/`

Fetches a document from a public URL, splits it into chunks, generates embeddings, and stores everything in PostgreSQL.

**Request:**
```json
{
  "url": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
  "source_type": "alert",
  "title": "CISA Known Exploited Vulnerabilities"
}
```

**Response:**
```json
{
  "document_id": 1,
  "chunks_created": 48,
  "message": "Successfully ingested 'CISA Known Exploited Vulnerabilities' into 48 chunks."
}
```

`source_type` accepts: `cve` | `article` | `alert` | `report`

---

### `POST /query/stream`

Embeds the question, retrieves the top-K most similar chunks from PostgreSQL, and streams the LLM answer via Server-Sent Events.

**Request:**
```json
{
  "question": "Which CVEs affect Windows Remote Desktop Protocol?",
  "top_k": 5
}
```

**SSE Response stream:**
```
event: sources
data: [{"content": "...", "source_title": "CISA Known Exploited Vulnerabilities", "source_url": "https://...", "similarity_score": 0.9134}]

event: token
data: {"token": "Based"}

event: token
data: {"token": " on"}

...

event: done
data: {}
```

---

### `GET /health`

```json
{"status": "ok"}
```

## Example Queries

**Note:** Before querying, ingest at least one document via `POST /ingest/`.
See [Suggested Data Sources](#suggested-data-sources) for ready-to-use URLs.

**Windows users:** Use Git Bash or replace `curl` with `curl.exe` in PowerShell.

```bash
curl -X POST http://localhost:8000/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the most recent critical vulnerabilities in Apache?", "top_k": 5}'

curl -X POST http://localhost:8000/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "What techniques do attackers use for privilege escalation?", "top_k": 3}'

curl -X POST http://localhost:8000/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "Which CVEs affect Windows Remote Desktop Protocol?", "top_k": 5}'
```

## Suggested Data Sources

| Source | URL | Type |
|---|---|---|
| NIST NVD CVE Feed | `https://services.nvd.nist.gov/rest/json/cves/2.0?resultsPerPage=20` | `cve` |
| CISA Advisories | `https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json` | `alert` |
| Krebs on Security | `https://krebsonsecurity.com/feed/` | `article` |
| SANS ISC | `https://isc.sans.edu/rssfeed_full.xml` | `article` |

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL async connection string | required |
| `OPENAI_API_KEY` | OpenAI API key | required |
| `EMBEDDING_MODEL` | Embedding model name | `text-embedding-3-small` |
| `LLM_MODEL` | Chat model name | `gpt-4o-mini` |
| `CHUNK_SIZE` | Max characters per chunk | `512` |
| `CHUNK_OVERLAP` | Overlap between chunks | `64` |
| `TOP_K_RESULTS` | Default number of chunks to retrieve | `5` |
