# Document Ingestion Pipeline in Production RAG Systems

## 1. Introduction

Document ingestion is the process of converting uploaded source files into searchable knowledge that a Retrieval-Augmented Generation (RAG) system can retrieve.

A reliable ingestion pipeline must handle file validation, storage, text extraction, normalization, chunking, embedding generation, and database persistence.

## 2. Document Upload and Validation

The ingestion workflow begins when a user uploads a document.

Before processing, the application should validate:

- File extension and MIME type.
- Maximum permitted file size.
- Whether the uploaded file is empty.
- Whether the file format is supported.
- Whether the user has permission to upload into the selected knowledge base.

Never trust the filename or MIME type supplied by the client alone. Validate the actual file content where practical.

## 3. Original Document Storage

The original document should be stored in object storage rather than directly inside the relational database.

Examples include Amazon S3, Google Cloud Storage, and Supabase Storage.

The database should store document metadata such as:

- Document ID.
- Organization ID.
- Knowledge base ID.
- Original filename.
- Storage path.
- MIME type.
- File size.
- Processing status.
- Upload timestamp.

A private storage bucket and short-lived signed download URLs help protect original files.

## 4. Text Extraction and Normalization

A document parser extracts readable text from supported file formats.

Common formats include:

- PDF using PyMuPDF.
- DOCX using python-docx.
- TXT and Markdown using standard file operations.
- HTML using BeautifulSoup.
- CSV using a CSV parser.

Normalization prepares extracted text for downstream processing.

Typical normalization operations include removing unnecessary whitespace, normalizing line endings, removing repeated empty lines, and preserving useful headings and paragraph boundaries.

For scanned PDFs, ordinary text extraction may return little or no text. Optical Character Recognition (OCR) can be added to extract text from page images.

## 5. Document Chunking

Chunking divides a long document into smaller sections.

A chunk should contain enough context to preserve its meaning without becoming unnecessarily large.

Two important chunking parameters are:

### Chunk Size

Chunk size controls the approximate amount of text stored in each chunk.

For example, a system may begin with a chunk size of 1,000 characters.

### Chunk Overlap

Overlap preserves context between adjacent chunks.

For example, with a chunk size of 1,000 characters and overlap of 150 characters, neighboring chunks share some text.

Overlap reduces the chance that an important sentence or concept becomes disconnected at a chunk boundary.

### Chunking Strategies

Common approaches include:

- Fixed-size chunking: splits text using a fixed character or token limit.
- Recursive chunking: attempts to split at paragraphs, sentences, or other natural boundaries.
- Semantic chunking: uses semantic similarity to identify meaningful section boundaries.
- Structure-aware chunking: uses document headings, tables, and sections to preserve document structure.

## 6. Embedding Generation

After chunking, an embedding model converts each text chunk into a numerical vector.

For example, the sentence-transformers/all-MiniLM-L6-v2 model generates 384-dimensional embeddings.

The embedding model used during query processing must be compatible with the model used to embed stored documents.

Changing embedding models may require re-embedding existing chunks.

Embeddings can be generated in batches to improve processing efficiency.

## 7. Database Persistence

Each processed chunk should be stored with its associated metadata and embedding.

A typical document chunk record contains:

- Chunk ID.
- Document ID.
- Organization ID.
- Chunk index.
- Chunk content.
- Embedding vector.
- Start and end character offsets.
- Page number, when available.
- Section title, when available.
- Embedding model identifier.
- Creation timestamp.

PostgreSQL with pgvector supports storing vectors alongside relational metadata.

## 8. Background Processing

Document ingestion can be expensive and should not block the upload request.

A background job architecture separates the upload API from document processing.

A typical workflow is:

1. The API validates and stores the uploaded file.
2. The API creates a document record.
3. The API dispatches a background task.
4. A worker downloads and processes the document.
5. The worker saves chunks and embeddings.
6. The worker updates the document processing status.

Celery with Redis can provide asynchronous job execution.

## 9. Reliability and Idempotency

A production ingestion pipeline must handle retries and partial failures.

Idempotency means processing the same document more than once should not create duplicate chunk records.

A common approach is to enforce a unique database constraint on document ID and chunk index, then use an upsert operation.

Additional reliability practices include:

- Retry transient network failures.
- Use bounded retry attempts.
- Track processing errors.
- Keep document statuses consistent.
- Clean up stale chunks when a document is reprocessed.
- Avoid marking a document indexed before all required writes succeed.

For stronger consistency, use database transactions or staged processing where appropriate.

## 10. Processing Statuses

A document processing lifecycle can use these statuses:

- uploaded: the file has been stored and registered.
- processing: a worker is processing the document.
- indexed: the document has been successfully indexed.
- failed: processing could not be completed.

The application should record useful error information when processing fails.

## 11. Performance Optimization

Ingestion performance can be improved through:

- Batched embedding generation.
- Appropriate worker concurrency.
- Efficient database upserts.
- Reusing loaded embedding models.
- Avoiding unnecessary document downloads.
- Monitoring processing time and memory usage.
- Separating CPU-intensive parsing from other tasks when necessary.

## 12. Security Considerations

Uploaded documents must be treated as untrusted input.

Important controls include:

- Restrict supported file types.
- Enforce upload size limits.
- Keep storage buckets private.
- Validate organization and knowledge base ownership.
- Prevent path traversal.
- Never expose service-role credentials to the frontend.
- Ensure workers only process authorized document records.
- Protect document content and embeddings with tenant-aware access controls.

## 13. Key Takeaway

A production document ingestion pipeline is more than extracting text and generating embeddings. It must reliably transform untrusted files into searchable, tenant-isolated knowledge while handling retries, failures, performance, and data consistency.