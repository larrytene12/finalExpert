# ============================================================
# rag/vector_store.py
# ============================================================
# Manages the global FAISS vector store.
# Responsibilities:
#   • Build a new index from a list of Document chunks
#   • Expose similarity_search_with_score for retrieval
#   • Track which source files have been indexed
# ============================================================

import logging
from typing import List, Optional, Tuple

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from rag.embedder import get_embedding_model

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level singletons
# ---------------------------------------------------------------------------
# _vector_store : None until at least one document has been indexed.
#                 The rest of the application must check for None before
#                 calling search functions.
# _doc_sources  : deduplicated set of filenames that are in the index.
# ---------------------------------------------------------------------------
_vector_store: Optional[FAISS] = None
_doc_sources: List[str] = []


def build_vector_store(chunks: List[Document]) -> Tuple[FAISS, List[str]]:
    """
    Create a FAISS index from the provided document chunks.

    This replaces any previously built index (i.e. calling this function
    again with new documents starts a fresh index rather than appending).
    If you need to *add* to an existing index, use ``add_documents`` instead.

    Parameters
    ----------
    chunks : List[Document]
        Pre-split document chunks with ``source_file`` metadata attached.

    Returns
    -------
    Tuple[FAISS, List[str]]
        The new vector store and the sorted list of unique source filenames.

    Raises
    ------
    ValueError
        If ``chunks`` is empty.
    RuntimeError
        If FAISS index creation fails.
    """
    global _vector_store, _doc_sources

    if not chunks:
        raise ValueError(
            "Cannot build a vector store from an empty list of chunks. "
            "Make sure at least one file was loaded successfully."
        )

    logger.info("Building FAISS index from %d chunks …", len(chunks))

    try:
        embedding_model = get_embedding_model()
        _vector_store = FAISS.from_documents(chunks, embedding_model)

        # Collect unique filenames from chunk metadata
        _doc_sources = sorted(
            {
                chunk.metadata.get("source_file", "unknown")
                for chunk in chunks
            }
        )

        logger.info(
            "FAISS index built successfully. Sources: %s", _doc_sources
        )
        return _vector_store, _doc_sources

    except Exception as exc:
        logger.error("Failed to build FAISS index: %s", exc)
        raise RuntimeError(
            f"Vector store creation failed: {exc}"
        ) from exc


def add_documents(chunks: List[Document]) -> None:
    """
    Add more document chunks to an *existing* vector store.

    If the vector store has not been initialised yet, it will be created
    from the provided chunks (equivalent to ``build_vector_store``).

    Parameters
    ----------
    chunks : List[Document]
        New chunks to add.
    """
    global _vector_store, _doc_sources

    if not chunks:
        logger.warning("add_documents called with an empty list — nothing to do.")
        return

    if _vector_store is None:
        logger.info(
            "No existing index — creating a new one from %d chunks.", len(chunks)
        )
        build_vector_store(chunks)
        return

    try:
        _vector_store.add_documents(chunks)
        new_sources = {
            chunk.metadata.get("source_file", "unknown") for chunk in chunks
        }
        for src in new_sources:
            if src not in _doc_sources:
                _doc_sources.append(src)
        _doc_sources.sort()
        logger.info("Added %d new chunks. Sources: %s", len(chunks), _doc_sources)

    except Exception as exc:
        logger.error("Failed to add documents to FAISS index: %s", exc)
        raise RuntimeError(f"Failed to add documents: {exc}") from exc


def similarity_search_with_score(
    query: str, k: int = 5
) -> List[Tuple[Document, float]]:
    """
    Run a semantic similarity search against the FAISS index.

    Parameters
    ----------
    query : str
        The user's question (in any language).
    k : int
        Number of top results to return (default 5).

    Returns
    -------
    List[Tuple[Document, float]]
        List of (Document, relevance_score) pairs, sorted by descending score.
        Lower FAISS L2 distance == higher similarity.

    Raises
    ------
    RuntimeError
        If the vector store has not been initialised yet.
    """
    if _vector_store is None:
        raise RuntimeError(
            "The vector store is empty. Please index at least one document first."
        )

    try:
        results = _vector_store.similarity_search_with_score(query, k=k)
        logger.debug(
            "Similarity search returned %d results for query: '%s'",
            len(results),
            query[:80],
        )
        return results
    except Exception as exc:
        logger.error("Similarity search failed: %s", exc)
        raise RuntimeError(f"Similarity search error: {exc}") from exc


def get_doc_sources() -> List[str]:
    """Return the list of source filenames currently indexed."""
    return list(_doc_sources)


def is_ready() -> bool:
    """Return True if the vector store has been initialised."""
    return _vector_store is not None


def reset() -> None:
    """Clear the vector store and source list (useful for testing)."""
    global _vector_store, _doc_sources
    _vector_store = None
    _doc_sources = []
    logger.info("Vector store reset.")
