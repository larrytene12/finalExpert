# ============================================================
# rag/retriever.py
# ============================================================
# Semantic retrieval layer:
#   1. Calls the vector store to get top-k similar chunks
#   2. Deduplicates chunks by (source_file, page) so the same
#      page is never shown twice in the context window
#   3. Formats the retrieved chunks into a structured context
#      string that is injected into the Mistral system prompt
# ============================================================

import logging
from typing import List, Tuple

from langchain_core.documents import Document

import rag.vector_store as vs

logger = logging.getLogger(__name__)

# Maximum number of candidates retrieved from FAISS before deduplication
TOP_K = 5


def retrieve_context(query: str) -> Tuple[str, List[str]]:
    """
    Retrieve the most relevant document chunks for a given query.

    Steps
    -----
    1. Run ``similarity_search_with_score(query, k=TOP_K)`` against FAISS.
    2. Deduplicate results by ``(source_file, page)`` — only the highest-
       scoring chunk per unique (file, page) pair is kept.
    3. Format each unique chunk into a labelled block:
       ``[File: <name> | Hal. <page>]:\n<content>``
    4. Return the assembled context string + a list of source labels
       (for display in the UI).

    Parameters
    ----------
    query : str
        The user's question, already translated to the target language
        (or the original if translation was skipped).

    Returns
    -------
    Tuple[str, List[str]]
        - ``context_text`` : formatted multi-block string for the LLM prompt
        - ``source_labels`` : deduplicated human-readable source references

    Raises
    ------
    RuntimeError
        Propagated from ``vector_store.similarity_search_with_score`` if
        the index is not ready.
    """
    if not vs.is_ready():
        raise RuntimeError(
            "No documents have been indexed yet. "
            "Please upload and index at least one file before chatting."
        )

    try:
        raw_results: List[Tuple[Document, float]] = vs.similarity_search_with_score(
            query, k=TOP_K
        )
    except Exception as exc:
        logger.error("Retrieval failed: %s", exc)
        raise

    # ── Deduplication ────────────────────────────────────────────────────
    # Key = (source_file, page).  Only the first (= highest-score) hit per
    # key is kept; FAISS already returns results sorted best-first.
    seen_keys: set = set()
    unique_chunks: List[Document] = []

    for doc, score in raw_results:
        source_file = doc.metadata.get("source_file", "Unknown")
        # FAISS pages are 0-indexed; display as 1-indexed for readability
        page_raw = doc.metadata.get("page", 0)
        page_display = int(page_raw) + 1

        key = (source_file, page_display)
        if key not in seen_keys:
            seen_keys.add(key)
            # Attach display page to metadata for use during formatting
            doc.metadata["_display_page"] = page_display
            unique_chunks.append(doc)

    logger.debug(
        "Retrieved %d raw results → %d unique chunks after deduplication.",
        len(raw_results),
        len(unique_chunks),
    )

    # ── Format context blocks ─────────────────────────────────────────────
    context_blocks: List[str] = []
    source_labels: List[str] = []

    for doc in unique_chunks:
        source_file = doc.metadata.get("source_file", "Unknown")
        page_display = doc.metadata.get("_display_page", 1)
        label = f"[File: {source_file} | Hal. {page_display}]"

        block = f"{label}:\n{doc.page_content.strip()}"
        context_blocks.append(block)
        source_labels.append(label)

    context_text = "\n\n---\n\n".join(context_blocks)

    return context_text, source_labels
