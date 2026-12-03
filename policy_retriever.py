"""Retrieve relevant policy sections using lightweight TF-IDF search."""

from collections import Counter
from math import sqrt, log
from pathlib import Path
import re


_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
    "by", "can", "could", "did", "do", "does", "for", "from", "had",
    "has", "have", "he", "her", "hers", "him", "his", "how", "i", "if",
    "in", "into", "is", "it", "its", "may", "might", "more", "most",
    "must", "no", "not", "of", "on", "or", "our", "ours", "she", "should",
    "so", "than", "that", "the", "their", "theirs", "them", "then",
    "there", "these", "they", "this", "those", "to", "too", "us", "was",
    "we", "were", "what", "when", "where", "which", "who", "why", "will",
    "with", "would", "you", "your", "yours",
}
_WORD_PATTERN = re.compile(r"[a-z0-9]+")
_SECTION_PATTERN = re.compile(r"(?m)^##[ \t]+(.+?)\s*$")


def _normalize_word(word: str) -> str:
    """Apply simple suffix and doubled-consonant normalization."""
    if len(word) > 4:
        for suffix in ("ing", "ed", "es", "s"):
            if word.endswith(suffix):
                word = word[:-len(suffix)]
                break

        if (
            len(word) > 2
            and word[-1] == word[-2]
            and word[-1] not in "aeiou"
        ):
            word = word[:-1]
    return word


def _tokenize(text: str) -> list[str]:
    """Return normalized, non-stopword tokens from text."""
    words = _WORD_PATTERN.findall(text.lower())
    return [
        normalized
        for word in words
        if (normalized := _normalize_word(word)) not in _STOPWORDS
        and normalized
    ]


def _load_chunks(policies_dir: str) -> list[dict[str, str]]:
    """Load Markdown sections, retaining each document title and heading."""
    chunks: list[dict[str, str]] = []
    for path in sorted(Path(policies_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = re.search(r"(?m)^#(?!#)[ \t]+(.+?)\s*$", text)
        title = title_match.group(1).strip() if title_match else path.stem
        sections = list(_SECTION_PATTERN.finditer(text))

        for index, match in enumerate(sections):
            body_start = match.end()
            body_end = (
                sections[index + 1].start()
                if index + 1 < len(sections)
                else len(text)
            )
            heading = match.group(1).strip()
            content = f"# {title}\n\n## {heading}\n{text[body_start:body_end].strip()}"
            chunks.append(
                {
                    "source": f"{path.name} — {heading}",
                    "content": content,
                }
            )
    return chunks


def retrieve_policies(
    query: str, policies_dir: str = "policies", top_k: int = 2
) -> list[dict]:
    """Return the top matching Markdown policy sections for a query.

    Similarity is computed with TF-IDF weighted cosine similarity. Results
    contain the source filename and section heading, section content, and a
    score rounded to three decimal places.
    """
    if top_k <= 0:
        return []

    chunks = _load_chunks(policies_dir)
    if not chunks:
        return []

    tokenized_chunks = [_tokenize(chunk["content"]) for chunk in chunks]
    query_counts = Counter(_tokenize(query))
    if not query_counts:
        return []

    document_frequencies: Counter[str] = Counter()
    for tokens in tokenized_chunks:
        document_frequencies.update(set(tokens))

    document_count = len(tokenized_chunks)
    idf = {
        term: log((document_count + 1) / (frequency + 1)) + 1
        for term, frequency in document_frequencies.items()
    }

    query_vector = {
        term: count * idf[term]
        for term, count in query_counts.items()
        if term in idf
    }
    if not query_vector:
        return []

    query_norm = sqrt(sum(weight * weight for weight in query_vector.values()))
    results: list[dict] = []
    for chunk, tokens in zip(chunks, tokenized_chunks):
        counts = Counter(tokens)
        vector = {
            term: count * idf[term]
            for term, count in counts.items()
            if term in query_vector
        }
        dot_product = sum(
            weight * query_vector[term] for term, weight in vector.items()
        )
        document_norm = sqrt(
            sum((count * idf[term]) ** 2 for term, count in counts.items())
        )
        if dot_product > 0 and document_norm > 0:
            results.append(
                {
                    **chunk,
                    "score": round(dot_product / (query_norm * document_norm), 3),
                }
            )

    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:top_k]
