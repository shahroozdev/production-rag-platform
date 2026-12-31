# Evaluation and Metrics for Production RAG Systems

## 1. Introduction

Evaluation measures how effectively a Retrieval-Augmented Generation system finds relevant information and generates accurate, grounded answers.

A production RAG system should be evaluated at multiple stages rather than relying only on whether an answer sounds correct.

Two important evaluation areas are retrieval evaluation and answer generation evaluation.

## 2. Evaluation Dataset

An evaluation dataset contains representative questions and expected results.

Each evaluation record can include:

- Question ID.
- User question.
- Expected answer.
- Relevant document or chunk IDs.
- Question category.
- Optional difficulty level.

Relevant chunk IDs identify which indexed chunks contain information needed to answer a question.

Evaluation datasets should include different query types:

- Definition questions.
- Exact keyword questions.
- Semantic questions.
- Multi-document questions.
- Reasoning questions.
- Ambiguous questions.
- Unanswerable questions.
- Adversarial questions.

Ground-truth labels should be reviewed carefully because incorrect relevance labels can produce misleading evaluation results.

## 3. Precision at K

Precision@K measures how many of the top K retrieved results are relevant.

The formula is:

Precision@K = Relevant results in top K / K

For example, suppose a system returns five chunks and two are relevant.

Precision@5 = 2 / 5 = 0.40

A higher precision means fewer irrelevant chunks are included in the retrieved results.

## 4. Recall at K

Recall@K measures how many of all known relevant chunks appear in the top K results.

The formula is:

Recall@K = Relevant results found in top K / Total relevant results

For example, suppose a question has four relevant chunks and the retriever finds three of them.

Recall@5 = 3 / 4 = 0.75

A higher recall means the system finds more of the information needed to answer a question.

## 5. Mean Reciprocal Rank (MRR)

Mean Reciprocal Rank measures how highly the first relevant result appears in the ranked search results.

For an individual question:

Reciprocal Rank = 1 / Rank of the first relevant result

Examples:

- Relevant result at position 1: reciprocal rank = 1.00.
- Relevant result at position 2: reciprocal rank = 0.50.
- Relevant result at position 4: reciprocal rank = 0.25.
- No relevant result: reciprocal rank = 0.

MRR is the average reciprocal rank across all evaluation questions.

A higher MRR means relevant information tends to appear closer to the top of search results.

## 6. Normalized Discounted Cumulative Gain (nDCG)

Normalized Discounted Cumulative Gain evaluates ranking quality while considering the relevance of multiple retrieved results.

It gives more importance to highly relevant results near the top of the ranking.

Unlike basic binary relevance metrics, nDCG can support graded relevance labels such as:

- 0: Not relevant.
- 1: Slightly relevant.
- 2: Relevant.
- 3: Highly relevant.

This metric is useful when several chunks may contribute different amounts of useful information to an answer.

## 7. Hit Rate at K

HitRate@K measures whether at least one relevant result appears in the top K retrieved results.

For each question:

- 1 means at least one relevant result was retrieved.
- 0 means no relevant result was retrieved.

The overall hit rate is the average across evaluation questions.

This metric gives a simple indication of how often retrieval finds something useful.

## 8. Retrieval Evaluation vs. Answer Evaluation

Retrieval evaluation measures whether the system finds the right information.

Answer evaluation measures whether the language model uses that information correctly.

A system may retrieve relevant chunks but still generate an incorrect answer.

Likewise, a language model may produce a plausible answer even when retrieval fails, which can hide retrieval problems.

Both stages should therefore be evaluated independently.

## 9. RAG Answer Quality Metrics

Common answer quality metrics include:

### Faithfulness

Faithfulness measures whether statements in the generated answer are supported by the retrieved context.

A faithful answer should not introduce unsupported factual claims.

### Answer Relevance

Answer relevance measures whether the generated response actually addresses the user's question.

A response can be factually correct but irrelevant to what the user asked.

### Context Precision

Context precision measures how much of the retrieved context is relevant to the question.

Higher context precision means less irrelevant information is passed to the language model.

### Context Recall

Context recall measures whether the retrieved context contains the information required to answer the question.

Missing relevant evidence can prevent the language model from producing a complete answer.

### Citation Correctness

Citation correctness measures whether generated citations refer to real retrieved sources and actually support the associated claims.

A citation should not merely point to a document that discusses the same general topic.

## 10. Evaluating Unanswerable Questions

A reliable RAG system should recognize when the knowledge base does not contain enough information to answer a question.

An unanswerable question is a question for which the available indexed documents provide insufficient supporting evidence.

The system should abstain rather than invent an answer.

Abstention evaluation can measure:

- Correct abstention: the system refuses to answer when evidence is missing.
- Incorrect abstention: the system refuses even though sufficient evidence exists.
- Unsupported answer: the system answers despite insufficient evidence.

These outcomes help measure whether the application knows when not to answer.

## 11. Comparing Retrieval Strategies

A RAG evaluation framework can compare several retrieval approaches:

### Vector Search

Retrieves chunks using semantic similarity between embeddings.

### Keyword Search

Retrieves chunks using lexical matching and full-text search.

### Hybrid Search

Combines vector and keyword results using a ranking fusion method such as Reciprocal Rank Fusion.

### Hybrid Search with Reranking

Retrieves candidate chunks using hybrid search and then reorders them with a reranking model.

Each approach should be evaluated on the same questions, relevance labels, and top K settings.

## 12. Evaluation Best Practices

Reliable evaluation requires:

- A sufficiently large and diverse question dataset.
- Human-reviewed relevance labels.
- Separate development and test datasets.
- Consistent retrieval settings.
- Repeatable evaluation runs.
- Category-level metric reporting.
- Tracking latency and processing cost.
- Testing unanswerable and adversarial queries.
- Recording changes between system versions.

A small evaluation dataset is useful during development but cannot establish production-level performance.

## 13. Key Takeaway

A production RAG evaluation framework should measure retrieval quality, answer quality, citation correctness, and the ability to abstain when evidence is insufficient. Combining quantitative metrics with human review provides a more reliable understanding of system performance.