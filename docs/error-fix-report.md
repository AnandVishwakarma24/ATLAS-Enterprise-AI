# ATLAS Error Fix Report

**Date:** 2026-12-25
**Scope:** Runtime errors reported in this chat and the related startup, document ingestion, and chat paths.

## Errors and fixes in chat sequence

### 1. Uvicorn import failure

**Error:** `ModuleNotFoundError: No module named 'Fastapi'`

**Cause and fix:** The FastAPI import used the wrong capitalization. The same startup module also contained misspelled imports (`pdantic`, `observabilit`, `app.memor`, and `classif_input` instead of `classify_input`), a wrong `Jinja2Templates` argument (`director`), and misspelled Pydantic `Field` constraints (`min_legth` and `ax_length`). These were corrected in [app/main.py](../app/main.py). Startup then revealed additional import-time blockers:

- The tracing decorator in [app/observability.py](../app/observability.py) returned from the wrong indentation level.
- A guardrail regex in [app/guardrails.py](../app/guardrails.py) placed an inline case-insensitive flag after a character, which Python rejects.
- LangGraph setup in [app/graph.py](../app/graph.py) used a misspelled conditional-edge method, an invalid target node, and a function object instead of the node name for an edge.
- [worker/ingest.py](../worker/ingest.py) passed `fromate` instead of `format` to `logging.basicConfig`.

Those startup blockers were corrected. The app module imported, and Uvicorn with reload served `/health/live` with HTTP 200.

### 2. `GET /api/documents` returned HTTP 500

**Error:** `TypeError: 'str' object is not callable`

**Cause and fix:** The SQL string and parameter tuple were joined without a comma, so Python tried to call the string. They are now separate arguments to `conn.execute()` in [app/main.py](../app/main.py). The endpoint passed a mocked-connection test and later returned HTTP 200 in the supplied server log.

### 3. `POST /api/documents/uploads` returned HTTP 500

**Error:** Psycopg rejected `%5` as a placeholder.

**Cause and fix:** The INSERT had invalid placeholders and a missing closing parenthesis. These were corrected to six `%s` placeholders for six supplied values. The S3 presign parameter was also corrected from `key` to `Key`. The AWS client helper in [app/aws.py](../app/aws.py) was updated to accept a service name and return a client when using the default AWS credential chain. The upload route passed a mocked database/S3 test.

### 4. PDF ingestion returned HTTP 502

**Error:** Adding the page index to extracted text raised `TypeError`.

**Cause and fix:** [worker/ingest.py](../worker/ingest.py) now returns `(1-based page number, extracted text)` pairs and treats empty page text as an empty string. A mocked PDF-reader test passed.

### 5. Bedrock embedding request was rejected

**Error:** `ValidationException` reported malformed input.

**Cause and fix:** Titan Embed Text V2 expects `inputText`, not `input`. The request in [app/aws.py](../app/aws.py) now sends the expected JSON content and accept headers. The default model ID and its example value were corrected in [app/config.py](../app/config.py) and [.env.examples](../.env.examples). A mocked request test verified the payload. No live Bedrock call was made.

### 6. Pinecone reported that the configured index was not found

**Error:** `404 NOT_FOUND` for `atlas-enterprise-ai-index`.

**Cause and fix:** [app/vector.py](../app/vector.py) checked `status` instead of the SDK's `status_code`, and index validation/readiness/return handling was scoped only to the 404 branch. It now creates an index on a 404, handles a concurrent-create conflict, validates existing or newly created indexes, waits for readiness, and returns the index. The vector upsert also referenced an undefined variable; the delete helper had misspelled names. Mocked tests passed for missing/existing indexes, upsert, and delete. No live Pinecone call was made.

### 7. Chat history access failed

**Error:** `TypeError: 'function' object does not support the context manager protocol`

**Cause and fix:** [app/memory.py](../app/memory.py) used `connection` instead of calling the factory. It now uses `connection()`. A mocked history query test passed.

### 8. Chat graph failed on `histroy`

**Error:** `NameError: name 'histroy' is not defined`

**Cause and fix:** The graph invocation in [app/graph.py](../app/graph.py) now passes the `history` argument. A focused test verified prior messages reach the graph.

### 9. Chat retrieval and response validation had additional defects

**Causes and fixes:**

- Corrected inconsistent spellings of the prior-question variable and the undefined `metadata` lookup in [app/graph.py](../app/graph.py).
- Corrected the graph state key from `uestion` to `question`, the source field spelling, and the response key from singular `source` to `sources` to match the UI/API.
- Fixed the no-evidence response and enabled its tracing decorator.
- In [app/guardrails.py](../app/guardrails.py), moved the accepted-input return outside the rejection branch. Rewrote padded injection/secret-detection regexes that failed representative inputs, and corrected the sensitive-output message so the API recognizes a blocked response and clears its sources.

Mocked end-to-end chat tests passed for a follow-up with citations, no evidence, input rejection, and sensitive-output blocking.

## Validation summary and remaining limits

- Python syntax checks passed for the changed modules.
- Pylance reported no errors in the updated graph and guardrail files; it did report one unused-parameter warning in the no-evidence handler.
- Uvicorn reload startup and `/health/live` were verified. Chat and upload path tests used mocked integrations.
- Database, S3, Bedrock, and Pinecone were not exercised end-to-end with live credentials/services.
- The supplied server log also showed a non-blocking Rius “already initialized” warning and a `/favicon.ico` 404; neither was part of the reported failures above or changed here.
