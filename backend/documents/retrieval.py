"""Text chunking and lexical passage retrieval for document questions."""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def split_text(text, size=1000, overlap=150):
    """Normalize whitespace and split text into overlapping character windows."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Chunk size must be positive and overlap must be smaller.")

    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks


def rank_passages(chunks, question, limit=4, minimum_score=0.01):
    """Return the most relevant passages using TF-IDF cosine similarity.

    Scores are lexical similarities, not probabilities or evidence that a
    generated answer is correct. Chunks need ``content`` and ``page`` fields.
    """
    if not chunks:
        return []

    documents = [chunk.content for chunk in chunks]
    vectors = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(
        documents + [question]
    )
    scores = cosine_similarity(vectors[-1], vectors[:-1]).flatten()
    ranked = sorted(range(len(chunks)), key=lambda index: scores[index], reverse=True)
    selected = [index for index in ranked[:limit] if scores[index] > minimum_score]
    return [
        {
            "index": number,
            "page": chunks[index].page,
            "excerpt": chunks[index].content,
            "score": round(float(scores[index]), 3),
        }
        for number, index in enumerate(selected, start=1)
    ]
