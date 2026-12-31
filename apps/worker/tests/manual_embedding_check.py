
import numpy as np
import torch

from app.services.embedding import (
    EMBEDDING_DIMENSION,
    encode_query,
    encode_texts,
    get_device,
    get_embedding_model,
)

print("Loading embedding model...")
print("Selected device:", get_device())

model = get_embedding_model()

print("Model loaded successfully.")
print("Model:", model)
print("Model dimension:", model.get_sentence_embedding_dimension())
print("Model device:", model.device)

texts = [
    "Production RAG systems retrieve relevant documents.",
    "Vector databases store numerical representations of text.",
    "FastAPI provides APIs for Python applications.",
]

print("\nGenerating embeddings...")

embeddings = encode_texts(texts, batch_size=2)

embedding_array = np.asarray(embeddings)

assert embedding_array.shape == (3, EMBEDDING_DIMENSION)
assert np.isfinite(embedding_array).all()

norms = np.linalg.norm(embedding_array, axis=1)

assert np.allclose(norms, 1.0, atol=1e-5)

print("Embedding shape:", embedding_array.shape)
print("Embedding norms:", norms)
print("Embedding dimension:", embedding_array.shape[1])

query_embedding = encode_query("What is a production RAG system?")

assert len(query_embedding) == EMBEDDING_DIMENSION

print("Query embedding dimension:", len(query_embedding))

if torch.cuda.is_available():
    print("GPU allocated memory:", round(
        torch.cuda.memory_allocated(0) / 1024**2, 2
    ), "MB")

print("\nREAL EMBEDDING TEST: PASSED")
