# ATLAS Enterprise AI

ATLAS is a single-workspace demonstration of an enterprise document assistant. It accepts documents, stores them in S3, extracts and embeds their text, indexes the vectors in Pinecone, and answers questions with citations using Amazon Bedrock and a LangGraph retrieval flow.

> **Demo status:** This project uses a fixed demo principal rather than real user authentication. The built-in authorization checks and deterministic guardrails are not a replacement for production identity, access-control, or security controls. Do not expose this demo publicly with real documents or credentials.

## Features

- Upload PDF, DOCX, TXT, and Markdown files through a browser flow using S3 presigned URLs.
- Extract document text, create Titan Text Embeddings V2 vectors, and store them in a tenant namespace in Pinecone.
- Retrieve authorized passages and generate answers with Amazon Nova Lite.
- Show source excerpts and page numbers with answers.
- Store document metadata, audit events, conversation history, feedback, and approval records in PostgreSQL.
- Provide deterministic input/output checks and a lightweight approval workflow.
- Render a browser interface with FastAPI, Jinja2, and static HTML/CSS/JavaScript.

## Architecture

| Area | Implementation |
| --- | --- |
| Web/API | FastAPI and Uvicorn (`app/main.py`) |
| UI | Jinja2 templates and static assets (`app/templates/`, `app/static/`) |
| Document storage | Amazon S3 |
| Text extraction | `pypdf` and `python-docx` |
| Embeddings and answer generation | Amazon Bedrock |
| Vector search | Pinecone serverless |
| Relational data | PostgreSQL (`infra/schema.sql`) |
| Retrieval flow | LangGraph (`app/graph.py`) |

## Requirements

- Windows, macOS, or Linux
- Python 3.14 (the version used by the current project setup)
- PostgreSQL
- AWS account access to the configured S3 bucket and Bedrock models
- Pinecone project/API key
- Optional: Rius API key for observability

## Setup

### 1. Create a virtual environment and install dependencies

Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 2. Configure environment variables

Create `.env` from the example only if you do not already have a configured `.env`:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.examples .env }
```

Edit `.env` and replace placeholder values. Never commit `.env` or paste real credentials into source files.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL |
| `AWS_REGION` | AWS region used for S3 and Bedrock |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Optional pair of AWS credentials; both must be set together. If omitted, boto3's normal credential chain is used. |
| `S3_BUCKET` | Bucket used for uploaded documents |
| `BEDROCK_EMBED_MODEL` | Embedding model; default is `amazon.titan-embed-text-v2:0` |
| `BEDROCK_CHAT_MODEL` | Chat model; default is `amazon.nova-lite-v1:0` |
| `EMBED_DIM` | Embedding/index dimension; default is `1024` |
| `PINECONE_API_KEY` | Pinecone API key |
| `PINECONE_INDEX_HOST` | Pinecone index **name** (despite the variable's legacy name) |
| `PINECONE_CLOUD`, `PINECONE_REGION` | Serverless index cloud and region |
| `PINECONE_READY_TIMEOUT` | Seconds to wait for a newly created index; default is `180` |
| `HITL_ENABLED` | Enables the demo approval-record flow; default is `true` |
| `MEMORY_TURNS` | Number of recent user/assistant turns to load; default is `6` |
| `RIUS_API_KEY` | Optional observability key |
| `RIUS_SERVICE_NAME` | Optional service name for Rius |
| `RIUS_DISABLED` | Set to `true` to disable Rius initialization |

The application creates a missing Pinecone index on its first vector operation when the API key has permission. It uses the configured dimension, cosine metric, cloud, and region. Existing indexes must have a matching dimension and cosine metric.

### 3. Initialize PostgreSQL

Run [infra/schema.sql](infra/schema.sql) against the database named by `DATABASE_URL` using your provider's SQL console or a PostgreSQL client. The schema creates the document, audit, feedback, approval, and chat-history tables. The app does not run schema migrations automatically.

### 4. Configure AWS and S3

- Enable access to the selected Bedrock embedding and chat models in the configured region.
- Give the AWS identity permission to invoke those models and use the configured S3 bucket.
- Configure the bucket's CORS policy to allow browser `PUT` requests from the local UI origin (for example, `http://127.0.0.1:8000`) with the `Content-Type` header.

## Run the application

From the repository root, with the virtual environment active and `.env` configured:

```powershell
uvicorn app.main:app --reload
```

Open:

- UI: <http://127.0.0.1:8000/>
- OpenAPI/Swagger: <http://127.0.0.1:8000/api/docs>
- Liveness check: <http://127.0.0.1:8000/health/live>
- Readiness check (requires PostgreSQL): <http://127.0.0.1:8000/health/ready>

## Typical workflows

### Upload and ingest a document

The browser flow requests an upload URL from `POST /api/documents/uploads`, uploads the file directly to S3, then calls `POST /api/documents/complete`. Completion starts ingestion synchronously: the app downloads the object, extracts text, creates embeddings, and upserts vectors to Pinecone.

Supported extensions are `.pdf`, `.docx`, `.txt`, and `.md`. The default maximum upload size is 10 MiB.

### Ask a question

Submit a question in the UI or call `POST /api/chat`. The chat flow checks the question, retrieves tenant-scoped passages, generates an answer when evidence is found, and returns source excerpts. Conversation history is associated with a conversation UUID.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health/live` | Process liveness |
| `GET` | `/health/ready` | PostgreSQL readiness |
| `POST` | `/api/documents/uploads` | Create a document record and presigned upload URL |
| `POST` | `/api/documents/complete` | Start document ingestion |
| `GET` | `/api/documents` | List documents visible to the demo principal |
| `POST` | `/api/chat` | Ask a question and receive an answer with sources |
| `GET` | `/api/conversations/{conversation_id}/messages` | Read conversation history |
| `POST` | `/api/feedback` | Save feedback |
| `GET` | `/api/admin/metrics` | Read document and feedback counts |
| `GET` | `/api/approvals` | List approval records |
| `POST` | `/api/approvals/{approval_id}/decision` | Record an approval decision |
| `GET` | `/api/admin/guardrails` | Read guardrail event counts |

Interactive request/response schemas are available at `/api/docs`.

## Validation and tests

Basic syntax check:

```powershell
python -m compileall -q app worker
```

`TEST/TEST_BEDROCK.py` makes live Bedrock requests. Run it only after configuring AWS credentials, model access, and the intended region; it is not an offline unit test.

## Important limitations

- `app/demo_context.py` supplies a fixed demo user and tenant. Real authentication and authorization are not implemented.
- Guardrails are deterministic application checks, not managed Bedrock guardrails or a substitute for security review.
- Approval decisions are records only; they do not execute actions.
- Document ingestion runs synchronously during the completion request.
- Live integration tests require configured AWS, PostgreSQL, and Pinecone services and may incur charges.
