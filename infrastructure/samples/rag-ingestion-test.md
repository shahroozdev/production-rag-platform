# Production RAG Platform — Test Knowledge Document

## Introduction

Retrieval-Augmented Generation (RAG) combines information retrieval with large language models. Instead of relying only on the model's training data, a RAG system retrieves relevant information from an external knowledge base.

## Document Processing

A document ingestion pipeline typically performs the following steps:

1. Upload the original document to object storage.
2. Extract and normalize its text.
3. Split the text into smaller overlapping chunks.
4. Generate vector embeddings for each chunk.
5. Store the chunks and embeddings in a vector database.

## Embeddings

An embedding is a numerical representation of text. Similar meanings should produce vectors that are close together in the embedding space.

This project uses the all-MiniLM-L6-v2 embedding model, which generates 384-dimensional vectors.

## Retrieval

When a user submits a question, the system generates a query embedding and searches for semantically similar document chunks.

The retrieved context is then supplied to a language model to generate a grounded answer with citations.

## Multi-Tenancy

Every organization must access only its own knowledge bases, documents, and document chunks. Organization IDs are used to maintain tenant boundaries.
