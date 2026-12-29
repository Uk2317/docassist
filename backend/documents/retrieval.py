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


def is_overview_question(question):
    """Identify common requests for a document-wide overview."""
    question = re.sub(r"[^a-z0-9 ]+", " ", question.lower())
    patterns = (
        r"\b(summarize|summarise|summary|overview)\b",
        r"\b(main|key|important)\s+(topics|points|ideas|takeaways|details)\b",
        r"\bwhat\b.*\b(written|about|says)\b",
    )
    return any(re.search(pattern, question) for pattern in patterns)


def rank_passages(chunks, question, limit=8, minimum_score=0.01):
    """Choose source passages for an LLM to answer a document question.

    Short documents are sent in full, including when the question shares no
    words with the document. Long documents are bounded to avoid oversized
    prompts: keyword matches are supplemented with evenly spaced passages.
    Lexical scores are similarities, not confidence or answer verification.
    """
    if not chunks or limit <= 0:
        return []

    def evenly_spaced(count):
        if count == 1:
            return [0]
        return [round(i * (len(chunks) - 1) / (count - 1)) for i in range(count)]

    scores = [0.0] * len(chunks)
    if len(chunks) <= limit:
        selected = list(range(len(chunks)))
    elif is_overview_question(question):
        selected = evenly_spaced(limit)
    else:
        try:
            documents = [chunk.content for chunk in chunks]
            vectors = TfidfVectorizer(
                stop_words="english", ngram_range=(1, 2)
            ).fit_transform(documents + [question])
            scores = cosine_similarity(vectors[-1], vectors[:-1]).flatten()
            ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
            matches = [i for i in ranked if scores[i] > minimum_score][: limit // 2]
        except ValueError:
            matches = []
        # Supplement lexical matches with document-wide coverage. This is a
        # best-effort sample, not a guarantee of semantic recall.
        selected = sorted(set(matches + evenly_spaced(limit)))[:limit]
        if matches:
            selected = sorted(set(matches + evenly_spaced(limit - len(matches))))

    return [
        {
            "index": number,
            "page": chunks[index].page,
            "excerpt": chunks[index].content,
            "score": round(float(scores[index]), 3),
        }
        for number, index in enumerate(selected, start=1)
    ]
