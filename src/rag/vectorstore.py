"""
Local vector store, backed by Chroma, with two collections:

  - style_guides       : retrieved by the Storyboard Writer
  - remotion_snippets   : retrieved by the Script Generator and, on retry,
                           by the Compiler & Fixer (keyed off the error text)

Embedding function -- a deliberate, documented tradeoff
---------------------------------------------------------
Chroma's *default* embedding function lazy-downloads a small ONNX model
from Hugging Face on first use. That's fine in a normal dev/CI environment
with open internet, but it is a hidden network dependency that makes the
RAG layer flaky to test and impossible to run fully offline.

Instead this module fits a small TF-IDF vectorizer once, over each
collection's own seed corpus, and uses that as the embedding function.
For a tightly-scoped, curated knowledge base like ours (16 style-guide
chunks, 12 Remotion snippets) TF-IDF cosine similarity is a perfectly
reasonable retrieval signal -- the vocabulary is small and the documents
are written with their distinguishing keywords front-loaded (style names,
transition names, error keywords). It is also fully deterministic, which
is what makes "retrieval relevance" testable without API keys.

For a larger or more semantically diverse corpus in production, swap
`TfidfEmbeddingFunction` for a real embedding model (Gemini's
text-embedding-004 or OpenAI's text-embedding-3-small) behind the same
`EmbeddingFunction` interface -- nothing else in this module would change.
"""

from __future__ import annotations

import json
import os
import pickle
from pathlib import Path
from typing import Any

import chromadb
from chromadb import EmbeddingFunction, Documents, Embeddings
from sklearn.feature_extraction.text import TfidfVectorizer

DATA_DIR = Path(__file__).parent / "data"
ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
PERSIST_DIR = Path(__file__).parent / "chroma_db"


class TfidfEmbeddingFunction(EmbeddingFunction):
    """Deterministic, offline embedding function. See module docstring."""

    @staticmethod
    def name() -> str:
        return "tfidf_offline_v1"

    def __init__(self, vectorizer_path: Path):
        self._path = vectorizer_path
        if vectorizer_path.exists():
            with open(vectorizer_path, "rb") as f:
                self._vec: TfidfVectorizer = pickle.load(f)
        else:
            self._vec = None  # fit() must be called before use

    def fit(self, corpus: list[str]) -> None:
        self._vec = TfidfVectorizer(max_features=512, ngram_range=(1, 2))
        self._vec.fit(corpus)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "wb") as f:
            pickle.dump(self._vec, f)

    def __call__(self, input: Documents) -> Embeddings:
        if self._vec is None:
            raise RuntimeError(f"TfidfEmbeddingFunction at {self._path} was never fit. Run seed_rag.py first.")
        matrix = self._vec.transform(input)
        return matrix.toarray().tolist()


def _load_jsonl_dir(directory: Path) -> list[dict[str, Any]]:
    records = []
    for path in sorted(directory.glob("*.jsonl")):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def get_client() -> chromadb.ClientAPI:
    PERSIST_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(PERSIST_DIR))


def seed_all(force: bool = False) -> None:
    """Build both collections from src/rag/data/. Idempotent unless force=True."""
    client = get_client()

    style_records = _load_jsonl_dir(DATA_DIR / "style_guides")
    snippet_records = _load_jsonl_dir(DATA_DIR / "remotion_snippets")

    _seed_collection(
        client,
        name="style_guides",
        records=style_records,
        text_fn=lambda r: r["text"],
        metadata_fn=lambda r: {"style": r["style"], "aspect": r["aspect"]},
        embedder_path=ARTIFACTS_DIR / "style_guides_tfidf.pkl",
        force=force,
    )
    _seed_collection(
        client,
        name="remotion_snippets",
        records=snippet_records,
        # Snippets are chunked atomically per usage pattern -- text + code
        # together, so a query about an error message and a query about a
        # desired effect both hit the same retrievable unit.
        text_fn=lambda r: f"{r['text']}\n\nExample:\n{r['code']}",
        metadata_fn=lambda r: {"topic": r["topic"]},
        embedder_path=ARTIFACTS_DIR / "remotion_snippets_tfidf.pkl",
        force=force,
    )


def _seed_collection(client, *, name, records, text_fn, metadata_fn, embedder_path, force):
    existing = {c.name for c in client.list_collections()}
    if name in existing and not force:
        return

    if name in existing and force:
        client.delete_collection(name)

    texts = [text_fn(r) for r in records]
    embedder = TfidfEmbeddingFunction(embedder_path)
    embedder.fit(texts)

    collection = client.create_collection(name=name, embedding_function=embedder)
    collection.add(
        ids=[r["id"] for r in records],
        documents=texts,
        metadatas=[metadata_fn(r) for r in records],
    )


def get_collection(name: str):
    client = get_client()
    embedder_path = ARTIFACTS_DIR / f"{name}_tfidf.pkl"
    embedder = TfidfEmbeddingFunction(embedder_path)
    return client.get_collection(name=name, embedding_function=embedder)


def query_style_guide(style_label: str, n_results: int = 4) -> list[dict]:
    """Retrieve style-guide chunks for an already-known style bucket.

    We use a metadata `where` filter (style == style_label) rather than
    pure semantic search here. The VideoIntent step has already done the
    disambiguation work of picking a bucket; re-running fuzzy vector search
    over the whole corpus at this point can let semantically-adjacent
    chunks from a *different* style bucket leak into the top-k on a small
    TF-IDF corpus (we saw this in practice: a bare vector query for
    "upbeat" occasionally surfaced a corporate chunk above the fourth
    upbeat chunk). Filtering first, then ranking only within that filtered
    set, is both more correct and a better demonstration of metadata
    filtering than relying on embedding distance alone.
    """
    collection = get_collection("style_guides")
    results = collection.query(
        query_texts=[f"{style_label} style visual treatment pacing captions transitions"],
        n_results=n_results,
        where={"style": style_label},
    )
    return _flatten(results)


def query_remotion_snippets(query_text: str, n_results: int = 3) -> list[dict]:
    collection = get_collection("remotion_snippets")
    results = collection.query(query_texts=[query_text], n_results=n_results)
    return _flatten(results)


def _flatten(results) -> list[dict]:
    out = []
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0] if results.get("distances") else [None] * len(ids)
    for i, d, m, dist in zip(ids, docs, metas, dists):
        out.append({"id": i, "document": d, "metadata": m, "distance": dist})
    return out


if __name__ == "__main__":
    seed_all(force=True)
    print("Seeded style_guides and remotion_snippets collections.")
