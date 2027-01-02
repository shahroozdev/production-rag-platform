# Production RAG Platform

A production-oriented, multi-tenant Retrieval-Augmented Generation (RAG)
platform designed to turn private organizational documents into
searchable knowledge and grounded AI answers.

The project is being developed as a modular monorepo. Its core
engineering concerns are document ingestion, hybrid retrieval, tenant
isolation, asynchronous processing, evaluation, and operational
resilience.

> **Project status:** The repository is under active development. The
> Python retrieval and ingestion foundations, Supabase-backed
> document/chunk storage, Redis/Celery processing, and retrieval
> evaluation workflow have been developed and exercised locally. The
> Next.js web application and some deployment/operations capabilities
> are planned architecture, not yet represented as completed production
> features. See [Implementation status](#implementation-status).

------------------------------------------------------------------------

## Contents

-   [Goals](#goals)
-   [Architecture at a glance](#architecture-at-a-glance)
-   [Technology stack](#technology-stack)
-   [Repository structure](#repository-structure)
-   [Core components](#core-components)
-   [Data model and tenancy](#data-model-and-tenancy)
-   [Document ingestion lifecycle](#document-ingestion-lifecycle)
-   [Retrieval and answer-generation
    lifecycle](#retrieval-and-answer-generation-lifecycle)
-   [Hybrid retrieval and Reciprocal Rank
    Fusion](#hybrid-retrieval-and-reciprocal-rank-fusion)
-   [Evaluation and quality](#evaluation-and-quality)
-   [Security model](#security-model)
-   [Local development](#local-development)
-   [Configuration and secrets](#configuration-and-secrets)
-   [Deployment topology](#deployment-topology)
-   [Observability and operations](#observability-and-operations)
-   [Backup and disaster recovery](#backup-and-disaster-recovery)
-   [Failure scenarios and recovery
    runbooks](#failure-scenarios-and-recovery-runbooks)
-   [Testing](#testing)
-   [Known limitations and roadmap](#known-limitations-and-roadmap)

------------------------------------------------------------------------

## Goals

The platform is intended to provide organizations with a private
knowledge layer over their documents.

Primary goals:

1.  **Multi-tenant isolation** --- every organization must only retrieve
    its own documents and chunks.
2.  **Reliable ingestion** --- uploaded documents move through an
    asynchronous, observable processing lifecycle.
3.  **Useful retrieval** --- combine semantic vector search with lexical
    full-text search.
4.  **Grounded responses** --- generated answers should be based on
    retrieved evidence and expose source references.
5.  **Measurable quality** --- retrieval changes should be assessed
    against a labeled evaluation dataset.
6.  **Recoverability** --- source documents and database records should
    be recoverable independently of transient processing infrastructure.
7.  **Modularity** --- API, worker, web application, and shared packages
    have separate responsibilities.

## Architecture at a glance

``` mermaid
flowchart TB
    U[User / Organization Member] --> WEB[Next.js Web Application]
    WEB --> API[FastAPI API]

    API --> AUTH[Supabase Auth]
    API --> DB[(Supabase PostgreSQL + pgvector)]
    API --> OBJ[(Supabase Storage)]
    API --> Q[Redis Queue]

    Q --> W[Celery Worker]
    W --> OBJ
    W --> PARSE[Document Parsing]
    PARSE --> CHUNK[Chunking]
    CHUNK --> EMB[Embedding Model]
    EMB --> DB

    API --> RET[Retrieval Service]
    RET --> V[Vector Search]
    RET --> K[PostgreSQL Full-Text Search]
    V --> F[RRF Fusion]
    K --> F
    F --> CTX[Retrieved Context]
    CTX --> LLM[LLM / Answer Generation]
    LLM --> API
    API --> WEB
```

### Architectural boundaries

-   **Web application:** user interface and client-side experience.
-   **API:** authentication-aware application boundary, request
    validation, orchestration, and response delivery.
-   **Worker:** background document processing; long-running work is
    kept out of request/response handling.
-   **Redis:** Celery broker and local background-job infrastructure. It
    is not the system of record for documents or chunks.
-   **Supabase Storage:** durable source-file storage.
-   **Supabase PostgreSQL:** application records, tenant relationships,
    document metadata, chunks, and retrieval indexes.
-   **pgvector:** vector similarity retrieval.
-   **PostgreSQL full-text search:** lexical retrieval.
-   **Embedding model:** converts document chunks and user queries into
    vectors in the same embedding space.
-   **LLM:** intended to generate answers using retrieved context.
    Model/provider selection is configurable by deployment.

The diagram describes the intended end-to-end architecture. Components
marked as planned or incomplete in this repository should not be
interpreted as deployed production services.

## Technology stack

  -----------------------------------------------------------------------
  Area                    Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Monorepo                Turborepo, pnpm         JavaScript workspace
                          workspaces              orchestration

  Frontend                Next.js                 Web application

  API                     Python, FastAPI,        HTTP API
                          Uvicorn                 

  Background jobs         Celery                  Asynchronous document
                                                  processing

  Queue / broker          Redis 7                 Celery task transport

  Database                Supabase PostgreSQL     Relational and
                                                  application data

  Vector retrieval        pgvector                Embedding similarity
                                                  search

  Keyword retrieval       PostgreSQL full-text    Lexical matching
                          search                  

  Object storage          Supabase Storage        Original uploaded
                                                  documents

  Embeddings              Sentence Transformers   Document/query
                                                  embeddings

  ML runtime              PyTorch                 Embedding inference

  Python tooling          uv, pytest, Ruff, mypy  Dependencies, tests,
                                                  quality

  Containers              Docker Compose          Local Redis service
  -----------------------------------------------------------------------

The current embedding model used in the development workflow is
`sentence-transformers/all-MiniLM-L6-v2`, which produces 384-dimensional
vectors. The database vector column and embedding configuration must
remain dimensionally consistent with the model.

## Repository structure

``` text
.
├── apps/
│   ├── api/                 # FastAPI application
│   ├── web/                 # Next.js frontend
│   └── worker/              # Celery worker and RAG services
├── packages/
│   ├── config/              # Shared configuration (workspace package)
│   └── ui/                  # Shared UI package
├── infrastructure/
│   ├── docker/              # Container-related assets
│   ├── evaluation/          # Retrieval evaluation outputs
│   ├── samples/             # Sample knowledge-base documents
│   ├── scripts/             # Operational and evaluation scripts
│   └── supabase/            # Supabase-related assets/migrations
├── docker-compose.yml       # Local Redis service
├── package.json             # Root JavaScript workspace scripts
├── pnpm-workspace.yaml
├── turbo.json
├── pyproject.toml            # Python project and dependencies
├── uv.lock                   # Locked Python dependencies
└── .python-version           # Python version pin
```

The tree shows the intended workspace boundaries. Some directories may
still be scaffolding while implementation proceeds.

## Core components

### Web application --- `apps/web`

The planned Next.js application is the user-facing workspace. Intended
capabilities include:

-   Organization and knowledge-base selection.
-   Document upload and processing status.
-   Knowledge-base document management.
-   Chat over authorized knowledge.
-   Source citations and retrieved-document inspection.
-   Retrieval/evaluation views as the product evolves.

The frontend must never be treated as a security boundary. Tenant
authorization and data access must be enforced by trusted
backend/database policies.

### API --- `apps/api`

The FastAPI service is the application boundary between the web client
and backend capabilities.

Responsibilities include:

-   HTTP routing and request validation.
-   Authentication and authorization integration.
-   Organization and knowledge-base scoping.
-   Document upload orchestration and status reporting.
-   Invoking retrieval and answer-generation workflows.
-   Returning structured responses and source metadata.

Long-running ingestion work belongs in the worker rather than being
performed synchronously inside an API request.

### Worker --- `apps/worker`

The Python worker contains the document and retrieval services and
executes asynchronous processing tasks.

Responsibilities include:

-   Reading source files from object storage.
-   Parsing supported formats.
-   Splitting extracted text into chunks.
-   Generating embeddings.
-   Persisting chunk records and vectors.
-   Updating document processing status.
-   Running retrieval/evaluation support tasks.

The worker should be safe to retry. Ingestion persistence uses
document/chunk identity and upsert behavior to reduce duplicate records
on repeated processing. A task retry must not create duplicate chunks
for the same document and chunk index.

### Redis and Celery

The local Compose configuration runs Redis 7 with:

-   AOF enabled.
-   Periodic RDB snapshots configured.
-   A named Docker volume for Redis data.
-   A health check using `redis-cli ping`.
-   A host binding restricted to `127.0.0.1:6379`.

Redis is a queue/broker component, not the canonical store for uploaded
files, document metadata, or indexed chunks. A Redis backup can help
preserve queue state, but the platform must be able to recover work from
durable database state if queued messages are lost.

### Supabase

Supabase provides the managed PostgreSQL database, authentication
integration, and object storage used by the platform.

PostgreSQL stores structured records and searchable chunks. Supabase
Storage stores original files. These are separate data assets and must
be backed up and restored separately.

### Embedding service

The embedding model transforms both document chunks and search queries
into vectors. The same model, preprocessing rules, and vector dimensions
must be used for indexing and querying.

Changing the embedding model or its dimensions is a data migration:
existing vectors should not be mixed with vectors from a different
embedding space. A model change requires a controlled re-embedding and
index-validation plan.

## Data model and tenancy

The logical data relationships are:

``` mermaid
erDiagram
    ORGANIZATION ||--o{ KNOWLEDGE_BASE : owns
    KNOWLEDGE_BASE ||--o{ DOCUMENT : contains
    DOCUMENT ||--o{ DOCUMENT_CHUNK : produces

    ORGANIZATION {
        uuid id
        string name
    }
    KNOWLEDGE_BASE {
        uuid id
        uuid organization_id
        string name
    }
    DOCUMENT {
        uuid id
        uuid organization_id
        uuid knowledge_base_id
        string filename
        string status
    }
    DOCUMENT_CHUNK {
        uuid id
        uuid organization_id
        uuid document_id
        int chunk_index
        vector embedding
        text content
    }
```

This is a conceptual relationship diagram, not a complete schema or
migration specification. The actual database schema and constraints are
authoritative.

### Tenant-scoping rules

-   Every tenant-owned query must be scoped to the authenticated
    organization.
-   Knowledge-base filters must be constrained to the same organization.
-   Chunk retrieval must not rely on a client-provided organization ID
    as proof of authorization.
-   The backend must derive or verify organization membership from the
    authenticated identity.
-   Database policies/RPC permissions must provide defense in depth.
-   Storage object paths and storage policies must prevent cross-tenant
    access.
-   Service-role credentials must remain server-side and must never be
    exposed to the browser.

A filter in application code is useful, but it is not a substitute for
database authorization policies.

### Document processing states

The document lifecycle uses explicit states. The database constraint
currently expects supported values such as:

-   `uploaded`
-   `processing`
-   `indexed`
-   `failed`

Use the database's allowed state values rather than inventing additional
states such as `completed`. A successful ingestion ends in the indexed
state.

## Document ingestion lifecycle

``` mermaid
sequenceDiagram
    participant User
    participant API
    participant Storage as Supabase Storage
    participant DB as PostgreSQL
    participant Redis
    participant Worker

    User->>API: Upload document
    API->>Storage: Store original file
    API->>DB: Create document record (uploaded)
    API->>Redis: Enqueue processing task
    API-->>User: Return document/job status

    Redis->>Worker: Deliver task
    Worker->>DB: Mark document processing
    Worker->>Storage: Read original file
    Worker->>Worker: Parse document
    Worker->>Worker: Split text into chunks
    Worker->>Worker: Generate embeddings
    Worker->>DB: Upsert chunks and vectors
    Worker->>DB: Mark document indexed
```

### Processing stages

1.  **Upload:** receive a supported file and store the original in
    object storage.
2.  **Record creation:** create a document record associated with its
    organization and knowledge base.
3.  **Enqueue:** publish a background processing task.
4.  **Parse:** extract text from the source format.
5.  **Chunk:** split extracted text into manageable, sentence-aware
    passages.
6.  **Embed:** create a vector for each chunk.
7.  **Persist:** store chunk text, metadata, offsets, tenant
    identifiers, and embeddings.
8.  **Finalize:** mark the document as indexed only after successful
    persistence.

### Idempotency and retries

The ingestion path should be retryable:

-   Use stable document identity.
-   Use `(document_id, chunk_index)` as the logical chunk upsert
    identity.
-   Upsert existing chunk positions instead of blindly inserting
    duplicates.
-   Remove stale trailing chunks when a reprocessed document produces
    fewer chunks.
-   Do not mark a document indexed until its chunk persistence succeeds.
-   Record failures in a way that supports diagnosis and retry.

If a worker crashes after writing some chunks, a retry should converge
on the correct indexed state rather than duplicate the document's
chunks.

## Retrieval and answer-generation lifecycle

The intended request flow is:

1.  Authenticate the user.
2.  Resolve the organization and authorized knowledge base.
3.  Validate the question and retrieval parameters.
4.  Embed the query using the same embedding model used for document
    chunks.
5.  Run vector similarity retrieval with tenant and knowledge-base
    filters.
6.  Run PostgreSQL full-text keyword retrieval with the same
    authorization scope.
7.  Merge candidate results using Reciprocal Rank Fusion.
8.  Select the final top-K chunks.
9.  Pass selected context to the configured LLM.
10. Return the answer with source references and relevant metadata.

The LLM should not be treated as the source of truth. Retrieved document
content is the evidence supplied to the generation step. If evidence is
insufficient, the application should be able to abstain rather than
fabricate an answer.

## Hybrid retrieval and Reciprocal Rank Fusion

The platform combines two retrieval strategies:

### Vector search

Vector search compares the query embedding with stored chunk embeddings.
It can find conceptually similar content even when the query and
document use different wording.

### Keyword search

Keyword search uses PostgreSQL full-text search over indexed chunk text.
The current SQL function uses an English text-search configuration and
`websearch_to_tsquery`.

This process normalizes words (for example, stemming singular/plural and
common word forms), but it does not provide general semantic
understanding or automatically recognize synonyms and abbreviations.

### Reciprocal Rank Fusion (RRF)

Vector similarity and full-text relevance scores are not directly
comparable. RRF combines the position of each chunk in each ranked
result list instead of comparing the raw scores.

For a chunk appearing in one or more result lists:

\[ RRF(chunk) = `\sum`{=tex}\_{r `\in `{=tex}rankings}
`\frac{1}{k + rank_r(chunk)}`{=tex} \]

-   `rank_r(chunk)` is the chunk's one-based position in a result list.
-   `k` is a smoothing constant; the implementation uses 60 by default.
-   A chunk found by both retrieval methods receives a contribution from
    both lists.
-   A chunk found by only one method receives one contribution.

The system retrieves a candidate set from each method, merges duplicate
chunk IDs, sorts by fused score, and returns the requested top-K
results.

### Retrieval diagnostics

The diagnostic retrieval path exposes vector results, keyword results,
fused candidates, and final results. Evaluation diagnostics include
candidate IDs/ranks and whether relevant chunks were found by each
stage.

This makes it possible to distinguish:

-   A relevant chunk not found by vector search.
-   A relevant chunk not found by keyword search.
-   A relevant chunk found by a retriever but lost outside the candidate
    depth.
-   A relevant chunk present in fused candidates but outside final
    top-K.

Query expansion, synonym handling, reranking, and other retrieval
enhancements should be evaluated against the same dataset before
adoption. Do not assume that a higher raw keyword score automatically
means better end-to-end answer quality.

## Evaluation and quality

Retrieval quality is measured using a labeled evaluation dataset with
questions and relevant chunk IDs.

Current evaluation work includes:

-   Precision@K.
-   Recall@K.
-   Mean Reciprocal Rank (MRR).
-   Vector/keyword/fused candidate diagnostics.
-   Comparison of RRF constants and candidate depths.

The evaluation runner is located at:

``` text
infrastructure/scripts/run_retrieval_evaluation.py
```

Evaluation outputs are stored under:

``` text
infrastructure/evaluation/
```

Example command from the repository root in the WSL terminal:

``` bash
PYTHONPATH=apps/worker uv run python infrastructure/scripts/run_retrieval_evaluation.py
```

### Interpreting metrics responsibly

-   Precision@K measures how many returned chunks are relevant.
-   Recall@K measures how many labeled relevant chunks were retrieved.
-   MRR rewards placing the first relevant result near the top.
-   Ground-truth labels must reflect genuinely useful evidence, not be
    changed merely to improve a score.
-   A metric change after correcting relevance labels is not, by itself,
    proof that the retrieval algorithm improved.
-   Compare runs using the same questions, labels, corpus, and
    evaluation configuration.

Evaluation JSON files are experiment artifacts, not backups of
production knowledge data.

## Security model

Security must be enforced at trusted boundaries.

### Authentication and authorization

-   Authenticate users before accessing private knowledge.
-   Verify organization membership and knowledge-base access on the
    server.
-   Never trust organization or knowledge-base IDs supplied by an
    untrusted client without authorization checks.
-   Apply organization scoping to every retrieval and
    document-management path.
-   Enforce authorization in database policies/RPC permissions as
    defense in depth.

### Secrets

-   Keep Supabase service-role keys, database credentials,
    model-provider keys, and signing secrets out of source control.
-   Do not put server credentials in `NEXT_PUBLIC_*` variables.
-   Do not log access tokens, passwords, private document contents, or
    secret environment values.
-   Rotate credentials after suspected exposure.

### File handling

-   Validate file type and size.
-   Treat uploaded files as untrusted input.
-   Avoid executing uploaded content.
-   Apply access controls to original files and derived content.
-   Consider retention and deletion requirements for both source files
    and indexed chunks.

### Production security checklist

Before exposing the platform to real users, verify:

-   [ ] Supabase Row Level Security policies are enabled and tested on
    tenant-owned tables.
-   [ ] Storage bucket policies prevent cross-tenant reads and writes.
-   [ ] RPC functions use safe privileges and validate tenant scope.
-   [ ] Service-role credentials are only used in trusted server
    environments.
-   [ ] API authorization is tested for cross-organization access
    attempts.
-   [ ] Upload limits and file validation are enforced.
-   [ ] Logs do not leak secrets or sensitive document content.
-   [ ] CORS, rate limiting, and request-size limits are configured.
-   [ ] Backups and restore procedures have been tested.

## Local development

### Prerequisites

The current development environment uses:

-   Python 3.12.x, pinned by `.python-version`.
-   `uv` for Python dependencies.
-   Node.js 22.x.
-   pnpm 10.x.
-   Docker Desktop with Docker Compose.
-   A Supabase project with the required schema, extensions, and storage
    bucket.
-   Environment variables for the API, worker, and database/storage
    integration.

### Start Redis

From the repository root:

``` bash
docker compose up -d redis
```

Check Redis health:

``` bash
docker compose ps
docker exec rag-redis redis-cli ping
```

Expected Redis response:

``` text
PONG
```

Redis data is stored in the `redis_data` named Docker volume.

**Important:** Do not use `docker compose down -v` or delete/prune the
Redis volume as a routine troubleshooting step. The `-v` flag removes
named volumes and destroys the local Redis persistence data.

### Install dependencies

Use the repository's lockfiles and pinned tool versions. Install Python
dependencies with `uv` and JavaScript workspace dependencies with pnpm
according to the root project configuration.

``` bash
uv sync
pnpm install
```

### Run retrieval evaluation

``` bash
PYTHONPATH=apps/worker uv run python infrastructure/scripts/run_retrieval_evaluation.py
```

API and worker startup commands should be taken from their current
application entrypoints and task configuration; they may evolve while
the project is under development.

## Configuration and secrets

Configuration is environment-specific. Keep local secrets in ignored
environment files and configure production secrets in the hosting
provider's secret manager.

Typical configuration categories include:

  Category     Examples
  ------------ --------------------------------------------------
  Supabase     Project URL, anon key, service-role key
  Database     Connection or pooler settings, if used directly
  Storage      Bucket name and object-path conventions
  Redis        Broker URL and result-backend settings
  Embeddings   Model identifier, vector dimension, device
  LLM          Provider, model name, API key, generation limits
  API          Environment, allowed origins, logging level
  Worker       Queue name, concurrency, retry policy

The table describes configuration categories, not a guarantee that every
variable name is already implemented. Consult the current settings
modules and deployment environment for exact names.

Never commit `.env` files, credentials, private keys, or production
exports.

## Deployment topology

The current low-cost development/deployment direction separates the
public web frontend from the private Python processing services:

  -----------------------------------------------------------------------
  Component               Intended location       Notes
  ----------------------- ----------------------- -----------------------
  Next.js frontend        Vercel                  Public web UI

  FastAPI API             Local/self-managed      Must be reachable
                          runtime during          securely by the
                          development             frontend when deployed

  Celery worker           Local/self-managed      Requires access to
                          runtime during          Redis, Supabase, and
                          development             model dependencies

  Redis                   Docker on the backend   Private network/local
                          host                    binding; not public

  PostgreSQL / pgvector   Supabase managed        Durable structured and
                          service                 vector data

  Original documents      Supabase Storage        Durable source files

  Embedding inference     Worker runtime          Local CPU/GPU or a
                                                  managed inference host

  LLM inference           Configured              Must be reachable from
                          provider/runtime        the trusted backend
  -----------------------------------------------------------------------

A Vercel-hosted frontend cannot call a developer's `localhost` API from
a user's browser. A real deployment requires a secure, reachable API
endpoint, HTTPS, authentication, CORS configuration, and appropriate
network controls.

Do not expose Redis, database administration ports, or worker internals
to the public internet.

## Observability and operations

Operational visibility should cover the complete document and query
lifecycle.

### Useful signals

-   API request count, latency, and error rate.
-   Worker queue depth and task age.
-   Task success/failure/retry counts.
-   Documents stuck in `uploaded` or `processing`.
-   Parsing and embedding duration.
-   Chunk counts per document.
-   Retrieval latency for vector and keyword branches.
-   Candidate counts and RRF ranking diagnostics.
-   LLM latency, token usage, and provider errors.
-   Database connection saturation and storage usage.

### Logging principles

-   Use structured logs with correlation IDs for API requests and
    background tasks.
-   Include document ID, organization ID, task ID, and stage where
    appropriate.
-   Avoid logging document contents, credentials, or personally
    identifiable information.
-   Record enough failure context to retry or investigate without
    exposing private data.

A tracing/LLM-observability integration may be added as the platform
matures. Do not assume a tracing backend is active unless it is
configured and deployed.

## Backup and disaster recovery

This section defines the recovery strategy. It is an operational design
and checklist; it does **not** claim that automated backups,
point-in-time recovery, cross-region replication, or disaster-recovery
drills are already configured.

### Recovery objectives

Set explicit Recovery Point Objective (RPO) and Recovery Time Objective
(RTO) values before production use.

-   **RPO:** maximum acceptable amount of data loss measured in time.
-   **RTO:** maximum acceptable time to restore service.

The project does not currently declare verified RPO/RTO guarantees.
Actual recovery capability depends on the Supabase plan, backup
configuration, storage backup method, hosting provider, and tested
procedures.

### What must be protected

  -----------------------------------------------------------------------
  Asset                   Why it matters          Recovery source
  ----------------------- ----------------------- -----------------------
  PostgreSQL data         Organizations,          Supabase
                          knowledge bases,        backups/exports
                          documents, chunk        
                          records, metadata,      
                          labels                  

  Original uploaded files Authoritative source    Supabase Storage
                          for reprocessing        backup/export

  Database schema and     Tables, indexes,        Version-controlled
  policies                functions, constraints, migrations and SQL
                          RLS                     

  Application source      API, worker, frontend,  Git repository
                          shared packages         

  Dependency locks        Reproducible runtime    `uv.lock`,
                                                  `pnpm-lock.yaml`

  Environment             Service connectivity    Secure secret manager /
  configuration           and runtime settings    protected offline
                                                  record

  Evaluation datasets     Repeatable              Version-controlled
                          retrieval-quality       fixtures
                          checks                  

  Redis state             Pending task messages   Redis persistence;
                          and broker state        preferably
                                                  reconstructible from
                                                  durable DB state
  -----------------------------------------------------------------------

**The original files and database records are more important than Redis
queue state.** Embeddings can be regenerated from source documents if
necessary, but this requires compute time and a working ingestion
pipeline.

### Backup strategy

#### 1. PostgreSQL

-   Confirm which backup and point-in-time recovery features are
    included in the active Supabase plan.
-   Enable the strongest practical backup schedule supported by the
    plan.
-   Periodically create an independent logical export of required
    application data and schema.
-   Store exports encrypted in a separate location/account from the
    primary database.
-   Include tables, indexes, RPC functions, constraints, extensions, and
    RLS policies in the recovery plan.
-   Record backup timestamps and verify that exports are readable.
-   Never store database dumps in a public repository.

A database backup alone does not include the original objects in
Supabase Storage.

#### 2. Supabase Storage

-   Maintain a separate backup/export process for original uploaded
    files.
-   Preserve object paths and the mapping between storage objects and
    document records.
-   Verify file counts and checksums where practical.
-   Protect exports with encryption and access controls.
-   Test restoring a sample object and reading it through the
    application.

#### 3. Redis

The local Compose service enables AOF and RDB persistence and stores
Redis data in a named volume. This helps local restart recovery, but it
is not a complete off-host disaster-recovery plan.

-   Keep Redis private.
-   Monitor memory and persistence health.
-   Back up Redis only if preserving broker state is operationally
    useful.
-   Treat queued tasks as reconstructible from durable document state.
-   After Redis loss, identify documents left in non-terminal states and
    safely re-enqueue them.

#### 4. Source and configuration

-   Push source changes to the remote Git repository.
-   Keep dependency lockfiles version-controlled.
-   Version database migrations and operational scripts.
-   Store secrets in a secure secret manager, not Git.
-   Maintain a protected record of required environment variable names
    and service dependencies.

### Recovery order

For a full environment rebuild, use this order:

1.  Provision a clean runtime and restore required
    secrets/configuration.
2.  Restore PostgreSQL schema, extensions, policies, functions, and
    data.
3.  Restore original objects into Supabase Storage, preserving object
    paths.
4.  Deploy compatible API and worker code.
5.  Provision Redis and recreate the required queues.
6.  Verify database connectivity, storage access, tenant policies, and
    worker connectivity.
7.  Reconcile document processing states.
8.  Re-enqueue eligible documents that were interrupted.
9.  Rebuild missing chunks/embeddings from original files if required.
10. Run retrieval tests and the evaluation dataset.
11. Verify cross-tenant isolation and application health before
    reopening traffic.

### Recovery validation

A backup is not proven until it has been restored.

At regular intervals:

-   Restore a database backup into a non-production environment.
-   Restore a sample of source files.
-   Verify document-to-file references.
-   Verify that chunk counts and vector dimensions are consistent.
-   Run a sample vector query and keyword query.
-   Run hybrid retrieval and evaluation tests.
-   Verify that a user from one organization cannot access another
    organization's records.
-   Record restore duration, missing assets, and corrective actions.

## Failure scenarios and recovery runbooks

### API unavailable

1.  Check the API process/container and recent logs.
2.  Check database and Redis connectivity.
3.  Verify required environment variables and secret validity.
4.  Restart the API only after identifying the likely cause.
5.  Run a health check and a tenant-scoped read before restoring
    traffic.

### Worker unavailable or queue backlog growing

1.  Check worker process health and logs.
2.  Check Redis health with `docker exec rag-redis redis-cli ping`.
3.  Inspect queue depth and oldest task age.
4.  Confirm Supabase and embedding-model connectivity.
5.  Restart the worker after resolving the underlying failure.
6.  Identify documents still marked `processing`.
7.  Retry only through an idempotent task path; do not blindly create
    duplicate chunks.

### Redis data loss

1.  Recreate Redis using the Compose service.
2.  Verify the broker is reachable.
3.  Query durable document records for `uploaded` or stale `processing`
    documents.
4.  Confirm each source object exists.
5.  Re-enqueue eligible documents.
6.  Verify that repeated processing does not duplicate chunks.
7.  Check that successful documents end in the database-supported
    `indexed` state.

Do not delete the Redis volume as a first-line troubleshooting action.
If a clean Redis reset is necessary, first understand which pending jobs
will be lost and how they will be reconstructed.

### Supabase database unavailable or damaged

1.  Confirm the scope of the incident and whether it is a provider
    outage or data issue.
2.  Avoid destructive schema changes or repeated restore attempts
    against the primary project.
3.  Check provider backup/PITR availability for the project and plan.
4.  Restore to a separate project/environment where possible.
5.  Restore schema, functions, policies, and data consistently.
6.  Validate storage references and tenant isolation.
7.  Reconnect API and workers using rotated/verified credentials.
8.  Run retrieval and ingestion smoke tests before switching traffic.

### Original files missing

1.  Stop automated reprocessing for affected documents.
2.  Identify missing object paths from document records.
3.  Restore objects from the independent storage backup.
4.  Verify checksums or file readability.
5.  Reprocess only after confirming the source files are intact.
6.  Mark unrecoverable documents clearly; do not silently treat them as
    indexed.

### Embedding model changed or vectors corrupted

1.  Stop mixing new embeddings with the old embedding space.
2.  Confirm the model identifier, preprocessing, and vector dimensions.
3.  Preserve the original source documents.
4.  Re-embed documents into a controlled migration/re-indexing process.
5.  Validate vector counts, dimensions, and retrieval quality.
6.  Switch retrieval to the new index only after validation.

### Credentials exposed

1.  Revoke or rotate the exposed credential immediately.
2.  Update the secret manager and affected runtime configuration.
3.  Restart services that hold the old credential.
4.  Review logs and access activity for unauthorized use.
5.  Verify that no secret remains in source history, build output, or
    public artifacts.
6.  Document the incident and corrective actions.

## Testing

The project uses pytest for Python tests. Run focused tests while
developing and the relevant full test suite before merging changes.

Examples:

``` bash
# Run a focused worker test module
PYTHONPATH=apps/worker uv run python -m pytest apps/worker/tests/test_retrieval.py -q

# Run the worker test suite
PYTHONPATH=apps/worker uv run python -m pytest apps/worker/tests -q
```

Retrieval changes should be tested at multiple levels:

-   Unit tests for validation and fusion logic.
-   Mocked tests for vector and keyword result merging.
-   SQL/RPC tests for filtering and keyword behavior.
-   Tenant-isolation tests.
-   Evaluation runs against a fixed labeled dataset.
-   Ingestion retry/idempotency tests.

A passing unit-test suite does not replace a restore test, a security
review, or a production load test.

## Implementation status

The repository is actively evolving. The following distinction is
intentional:

### Implemented and exercised during development

-   Turborepo/pnpm and uv-based monorepo foundation.
-   FastAPI application foundation.
-   Python document processing and chunking services.
-   Sentence-aware chunking tests.
-   Sentence Transformer embedding generation.
-   Supabase-backed document and chunk persistence.
-   Celery/Redis background processing foundation.
-   PostgreSQL vector retrieval and full-text keyword retrieval.
-   Hybrid retrieval with RRF and diagnostic candidate information.
-   Labeled retrieval evaluation workflow and experiment outputs.
-   Local Redis Compose service with persistent volume configuration.

### Planned, incomplete, or requiring production verification

-   Complete Next.js user experience.
-   End-to-end production authentication and authorization verification.
-   Complete production-ready chat/LLM orchestration and citation UX.
-   Automated backup orchestration for database and object storage.
-   Tested disaster-recovery automation and documented RPO/RTO
    guarantees.
-   Production deployment of API and worker with secure networking.
-   Centralized metrics, alerting, and tracing.
-   Load, security, and recovery testing at production scale.

Update this section as capabilities are implemented and verified. Do not
mark a capability complete solely because its directory, dependency, or
architecture diagram exists.

------------------------------------------------------------------------

## Operational principles

1.  PostgreSQL and object storage are durable sources of truth; Redis is
    infrastructure for asynchronous work.
2.  Preserve original documents so derived chunks and embeddings can be
    rebuilt.
3.  Keep ingestion idempotent and safe to retry.
4.  Enforce tenant authorization in trusted backend and database layers.
5.  Treat embedding-model changes as controlled data migrations.
6.  Measure retrieval changes against stable, honest ground truth.
7.  Keep secrets out of source control and client bundles.
8.  Never consider a backup strategy complete until restoration has been
    tested.
9.  Document operational guarantees only after they have been configured
    and verified.
