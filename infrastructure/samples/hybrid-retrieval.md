# Hybrid Retrieval in Production RAG Systems

## 1. Introduction

Retrieval is the process of finding relevant information from a knowledge base in response to a user's question.

A RAG system needs accurate retrieval because the language model depends on retrieved content to generate grounded answers.

Two common retrieval approaches are vector search and keyword search.

Hybrid retrieval combines both approaches to improve search quality.

## 2. Vector Search

Vector search finds content based on semantic similarity rather than exact keyword matches.

The process works as follows:

1. Convert document chunks into embeddings.
2. Store the embeddings in a vector database.
3. Convert the user's question into an embedding.
4. Compare the question embedding with stored document embeddings.
5. Return the closest matching chunks.

Cosine similarity is commonly used to measure the similarity between vectors.

PostgreSQL with the pgvector extension supports vector similarity search.

For cosine distance, a smaller distance indicates more similar vectors.

Vector search is useful when a question uses different wording from the source document but expresses a similar meaning.

For example, a user may ask "How does the system find useful information?" while a document describes "retrieving relevant knowledge."

## 3. Keyword Search

Keyword search identifies documents containing terms that match a user's query.

PostgreSQL provides full-text search functionality through functions such as:

- to_tsvector: converts document text into searchable tokens.
- to_tsquery: creates a structured search query.
- websearch_to_tsquery: converts natural search input into a query.
- ts_rank: calculates a relevance score.
- ts_rank_cd: calculates a cover-density ranking score.

A generated tsvector column can store searchable representations of document content.

A GIN index can accelerate full-text searches over this column.

Keyword search is particularly useful for exact technical terms, product names, identifiers, and error messages.

## 4. Vector Search vs. Keyword Search

Vector search and keyword search solve different problems.

Vector search understands semantic similarity, while keyword search focuses on matching terms.

For example:

Question: "Which model creates 384-dimensional vectors?"

A keyword search can identify the exact phrase "384-dimensional" in a document.

A vector search can find semantically related explanations even when the document uses different wording.

Neither approach is perfect for every query.

## 5. Hybrid Retrieval

Hybrid retrieval combines the results of vector search and keyword search.

A typical hybrid retrieval workflow is:

1. Receive a user question.
2. Run vector similarity search.
3. Run full-text keyword search.
4. Collect candidate chunks from both searches.
5. Merge duplicate chunk IDs.
6. Combine rankings using a fusion algorithm.
7. Return the highest-ranked chunks.

This approach benefits from both semantic understanding and exact term matching.

## 6. Reciprocal Rank Fusion (RRF)

Reciprocal Rank Fusion is a ranking algorithm that combines results from multiple ranked lists.

Instead of directly comparing different scoring systems, RRF uses each result's position in its search ranking.

The formula is:

RRF score = sum of 1 / (k + rank)

Where:

- k is a constant, commonly 60.
- rank is the position of a document in an individual result list.
- Each search result contributes to the final score.

A chunk appearing near the top of multiple search lists receives a higher combined score.

### Example

Suppose a chunk appears at rank 1 in vector search and rank 2 in keyword search.

With k = 60:

Vector contribution = 1 / 61

Keyword contribution = 1 / 62

The final RRF score is the sum of these two contributions.

A chunk found by only one search receives only one contribution.

RRF is useful because vector similarity scores and keyword relevance scores may have different scales.

## 7. Candidate Retrieval and Top K

Top K controls how many search results are returned.

For example, top_k = 5 means the application requests five candidate chunks.

A hybrid retrieval system may retrieve more candidates from each search method before combining them.

This gives the fusion algorithm more opportunities to find useful results.

The final result list is sorted by the combined RRF score and limited to the requested top K.

## 8. Metadata and Tenant Filtering

Retrieval must apply metadata filters before returning results.

Common filters include:

- Organization ID.
- Knowledge base ID.
- Document ID.
- Document type.
- Access permissions.

For multi-tenant applications, organization filtering is essential.

A search query must never return chunks belonging to another organization.

Filtering should be enforced in the database query or trusted backend layer rather than relying on frontend filtering.

## 9. Database Indexing

Search performance depends on appropriate indexes.

Common PostgreSQL indexes include:

- HNSW indexes for approximate nearest-neighbor vector search.
- IVFFlat indexes for approximate vector search.
- GIN indexes for full-text search.
- B-tree indexes for relational filters such as organization ID and document ID.

HNSW is a graph-based approximate nearest-neighbor indexing method.

Approximate search can improve performance on large datasets, although it may not always return the exact nearest neighbors.

The query planner chooses an execution strategy based on available indexes, table statistics, and estimated query costs.

On very small datasets, PostgreSQL may prefer a sequential scan or another simpler index rather than a specialized search index.

## 10. Reranking

Reranking is an optional stage that improves the ordering of retrieved candidates.

A reranker evaluates the relationship between the original query and each candidate chunk.

Unlike basic embedding similarity, a cross-encoder reranker processes the query and candidate text together.

A common architecture is:

1. Retrieve a larger candidate set using hybrid search.
2. Apply a reranking model.
3. Select the highest-scoring chunks.
4. Pass those chunks to the language model.

Reranking can improve relevance but adds computational cost and latency.

## 11. Common Retrieval Challenges

Production retrieval systems must handle:

- Queries with ambiguous wording.
- Exact identifiers and technical terminology.
- Documents with overlapping content.
- Poor-quality embeddings.
- Irrelevant candidate chunks.
- Large result sets.
- Incorrect tenant filters.
- Latency and database resource constraints.

Retrieval quality should be measured using a labeled evaluation dataset rather than judged only by a few manual searches.

## 12. Key Takeaway

Hybrid retrieval combines semantic vector search and lexical keyword search. Reciprocal Rank Fusion provides a practical way to merge their rankings. Metadata filtering, database indexing, and evaluation are essential for building reliable production retrieval systems.