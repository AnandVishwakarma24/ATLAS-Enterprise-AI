<div align="center">

# ATLAS Enterprise AI

### Enterprise Document Assistant with RAG, LangGraph, Amazon Bedrock, and Pinecone

Document ingestion · Grounded chat · Conversation memory · Guardrails · Approval records · Observability

[Overview](#overview) · [Architecture](#architecture) · [Quick Start](#quick-start) · [API](#api-reference) · [Security](#security-and-limitations)

</div>

---

## Overview

ATLAS is a single-workspace demonstration of an enterprise document assistant. Users upload documents through a browser interface, ask questions about indexed content, and receive answers with source excerpts. The application uses FastAPI, LangGraph, Amazon Bedrock, Pinecone, PostgreSQL, and Amazon S3.

> **Project status:** This is a learning/demo project, not a production-ready security boundary. It uses a fixed demo principal rather than real authentication. Do not expose it publicly or use it with sensitive documents without implementing proper identity, access control, and operational safeguards.

## Key Features

| Capability | Description |
| --- | --- |
| Document uploads | Browser uploads files directly to a private S3 bucket using presigned URLs. |
| Document ingestion | Extract text from PDF, DOCX, TXT, and Markdown files, embed it, and index it in Pinecone. |
| Retrieval-augmented chat | Retrieve tenant-scoped passages and generate grounded answers with Amazon Bedrock. |
| Source excerpts | Return document titles, page numbers, and excerpts with answers. |
| Conversation memory | Persist recent turns in PostgreSQL for follow-up questions. |
| Input/output checks | Apply deterministic checks for selected prompt-injection phrases and sensitive output patterns. |
| Human review | Record selected approval requests and decisions; decisions do not execute actions. |
| Audit and feedback | Persist audit events, feedback, document metadata, approvals, and conversations in PostgreSQL. |
| Optional observability | Initialize GlassFlow Rius tracing when configured. |
| Web UI | Use the included HTML, CSS, and JavaScript interface. |

## Technology Stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| Backend | Python, FastAPI, Uvicorn | HTTP API and application server |
| Frontend | Jinja2, HTML, CSS, JavaScript | Browser interface |
| Workflow | LangGraph | Stateful retrieval and generation flow |
| Chat model | Amazon Bedrock Nova Lite | Generate answers |
| Embedding model | Amazon Bedrock Titan Text Embeddings V2 | Create 1,024-dimensional vectors |
| Vector database | Pinecone | Similarity search over document chunks |
| Object storage | Amazon S3 | Store original uploaded documents |
| Relational database | PostgreSQL | Store application records and conversation history |
| Observability | GlassFlow Rius | Optional tracing |

## Architecture

```mermaid
flowchart LR
    Browser[Browser UI] -->|Request upload URL| API[FastAPI]
    API -->|Presigned URL| Browser
    Browser -->|PUT document| S3[Amazon S3]
    Browser -->|Complete upload| API
    API -->|Synchronous ingestion| Worker[worker/ingest.py]
    Worker -->|Read object| S3
    Worker -->|Extract and embed| Bedrock[Amazon Bedrock]
    Worker -->|Upsert vectors| Pinecone[Pinecone]
    Worker -->|Metadata and audit| PostgreSQL[(PostgreSQL)]

    Browser -->|Question| API
    API --> Graph[LangGraph RAG flow]
    Graph -->|Conversation history| PostgreSQL
    Graph -->|Embed and retrieve| Bedrock
    Graph -->|Vector search| Pinecone
    Graph -->|Grounded response| Bedrock
    Graph -->|Answer and sources| API
    API -.->|Optional traces| Rius[GlassFlow Rius]
```

Document ingestion runs synchronously during the completion request. Move it to a durable background job system before supporting larger workloads or production traffic.

## Repository Structure

```text
.
├── app/
│   ├── main.py             # FastAPI routes and UI
│   ├── graph.py            # LangGraph retrieval/generation flow
│   ├── aws.py              # S3 and Bedrock clients
│   ├── vector.py           # Pinecone index, search, and upsert
│   ├── db.py               # PostgreSQL connections and audit helper
│   ├── memory.py           # Conversation persistence
│   ├── guardrails.py       # Deterministic input/output checks
│   ├── observability.py    # Rius initialization and tracing
│   ├── config.py           # Environment-backed settings
│   ├── templates/          # Jinja2 templates
│   └── static/             # Browser CSS and JavaScript
├── worker/
│   └── ingest.py           # File parsing and indexing
├── infra/
│   └── schema.sql          # PostgreSQL schema
├── scripts/
│   └── init_db.py          # Apply and verify the database schema
├── docs/                   # Setup and project documentation
├── requirements.txt
├── .env.examples
└── LICENSE
```

## Prerequisites

- Python 3.14 (used by the current project setup)
- PostgreSQL
- AWS account access to the configured S3 bucket and Bedrock models
- Pinecone project and API key
- Optional GlassFlow Rius API key

## Quick Start

### 1. Create a virtual environment and install dependencies

Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 2. Configure environment variables

Create `.env` from the example only if you do not already have a configured `.env`.

Windows PowerShell:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.examples .env }
```

Linux or macOS:

```bash
test -f .env || cp .env.examples .env
```

Edit `.env` and replace all placeholder values. Do not commit `.env` or paste real credentials into source files.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL |
| `AWS_REGION` | AWS region for S3 and Bedrock |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Optional credential pair; set both or neither. If omitted, boto3 uses its standard credential chain. |
| `S3_BUCKET` | Private bucket used for document uploads |
| `BEDROCK_EMBED_MODEL` | Embedding model; default `amazon.titan-embed-text-v2:0` |
| `BEDROCK_CHAT_MODEL` | Chat model; default `amazon.nova-lite-v1:0` |
| `EMBED_DIM` | Vector dimension; default `1024` |
| `PINECONE_API_KEY` | Pinecone API key |
| `PINECONE_INDEX_HOST` | Pinecone index **name** (legacy setting name) |
| `PINECONE_CLOUD`, `PINECONE_REGION` | Serverless index cloud and region |
| `PINECONE_READY_TIMEOUT` | Wait limit for index readiness; default `180` seconds |
| `HITL_ENABLED` | Enable the demo approval-record flow; default `true` |
| `MEMORY_TURNS` | Recent conversation turns to load; default `6` |
| `RIUS_API_KEY` | Optional Rius API key |
| `RIUS_SERVICE_NAME` | Optional Rius service name |
| `RIUS_DISABLED` | Set to `true` to disable Rius initialization |

The application creates a missing Pinecone index on its first vector operation if the API key is allowed to create indexes. The index must use the configured dimension and cosine metric.

### 3. Initialize PostgreSQL

Run the schema initializer from the repository root:

```powershell
python scripts\init_db.py
```

The script loads `DATABASE_URL` from `.env`, applies [infra/schema.sql](infra/schema.sql), and verifies the required tables. The database must be reachable and provisioned before starting the application.

### 4. Configure AWS and S3

- Enable Amazon Bedrock access for the configured Nova Lite and Titan Text Embeddings V2 models in the selected region.
- Provide AWS permissions for Bedrock model invocation and the configured S3 bucket. Use an AWS profile or workload role when possible; if using access keys, configure both key variables.
- Configure S3 CORS to allow browser `PUT` requests from the UI's exact origin and the `Content-Type` header. For local development, common origins are `http://127.0.0.1:8000` and `http://localhost:8000`.
- Keep the bucket private.

### 5. Start the application

From the repository root, with the virtual environment active and `.env` configured:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open:

- App: <http://127.0.0.1:8000/>
- OpenAPI documentation: <http://127.0.0.1:8000/api/docs>
- Liveness: <http://127.0.0.1:8000/health/live>
- Readiness (checks PostgreSQL): <http://127.0.0.1:8000/health/ready>

## Typical Workflows

### Upload and ingest a document

The UI requests an upload URL from `POST /api/documents/uploads`, uploads the file directly to S3, then calls `POST /api/documents/complete`. Completion downloads the object, extracts text, creates embeddings, and upserts vectors to Pinecone synchronously.

Supported extensions are `.pdf`, `.docx`, `.txt`, and `.md`. The default maximum size is 10 MiB. Scanned PDFs without extractable text are not OCR-processed.

### Ask a question

Ask a question in the UI or call `POST /api/chat`. The chat flow checks the input, loads recent history, retrieves relevant passages, and generates a grounded answer with source excerpts when evidence is found.

## API Reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Browser app |
| `GET` | `/health/live` | Liveness check |
| `GET` | `/health/ready` | PostgreSQL readiness check |
| `POST` | `/api/documents/uploads` | Create document record and presigned URL |
| `POST` | `/api/documents/complete` | Start document ingestion |
| `GET` | `/api/documents` | List documents visible to the demo principal |
| `POST` | `/api/chat` | Ask a question |
| `GET` | `/api/conversations/{conversation_id}/messages` | Read conversation messages |
| `POST` | `/api/feedback` | Save feedback |
| `GET` | `/api/admin/metrics` | Read document and feedback counts |
| `GET` | `/api/approvals` | List approval records |
| `POST` | `/api/approvals/{approval_id}/decision` | Record an approval decision |
| `GET` | `/api/admin/guardrails` | Read guardrail event counts |

See `/api/docs` for request and response schemas.

## Testing

Basic Python syntax check:

```powershell
python -m compileall -q app worker
```

`TEST/TEST_BEDROCK.py` sends live requests to Amazon Bedrock. Run it only with valid AWS credentials, model access, and the intended region; it is not an offline unit test. Live integration checks can incur service charges.

## Security and Limitations

- `app/demo_context.py` uses a fixed demo user and tenant. Real authentication and role-based authorization are not implemented.
- Guardrails are deterministic application checks, not a replacement for IAM, input review, or managed Bedrock guardrails.
- Approval decisions are records only and do not execute requested actions.
- Document ingestion is synchronous.
- Configure TLS, rate limits, least-privilege IAM, secret management, tenant isolation, monitoring, and backups before any production use.
- Live integration requires reachable PostgreSQL, AWS, and Pinecone services.

## Deployment

The repository includes a Dockerfile, a GitHub Actions CI/CD workflow, and a Render Blueprint (`render.yaml`). The Render Blueprint builds the Dockerfile, uses `/health/live` for health checks, and requires secret values to be entered in the Render dashboard.

In Render, create a new Blueprint from this repository and complete the prompted environment values. The service uses the free plan by default. A successful container start does not prove that PostgreSQL, AWS, or Pinecone are reachable.

## Troubleshooting

| Symptom | Checks |
| --- | --- |
| `ModuleNotFoundError: No module named 'Fastapi'` | Use the correct lowercase `fastapi` import and run Uvicorn from the repository root in the active environment. |
| `/health/ready` fails | Check PostgreSQL availability, `DATABASE_URL`, and schema initialization. |
| Browser upload fails | Check the exact UI origin in S3 CORS, S3 permissions, bucket name, and presigned URL. |
| Upload completion returns 502 | Read server logs; check S3 object access, Bedrock model access, embedding dimension, and Pinecone permissions. |
| Pinecone index error | Check the API key, index-creation quota, cloud/region, dimension, and cosine metric. |
| Bedrock validation or access error | Check the model ID, request access, IAM permissions, region, and model request format. |
| Chat returns no sources | Confirm ingestion completed and the document is visible to the configured demo tenant/principal. |

## License

This project is distributed under the [Apache License 2.0](LICENSE).
