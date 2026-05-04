# ============================================================
# rag/embedder.py
# ============================================================
# Singleton pattern for HuggingFace multilingual embedding model.
# The model is loaded ONCE at startup and reused for all queries
# and document indexing — preventing expensive repeated downloads.
# ============================================================

import logging

try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:  # pragma: no cover
    from langchain_community.embeddings import HuggingFaceEmbeddings
    logging.getLogger(__name__).warning(
        "langchain_huggingface is not installed; falling back to langchain_community.HuggingFaceEmbeddings. "
        "Install langchain-huggingface to remove the deprecation warning."
    )

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Singleton storage — module-level variable, initialised lazily on first call
# ---------------------------------------------------------------------------
_embedding_model: HuggingFaceEmbeddings | None = None

# Model chosen for broad multilingual support (50+ languages) and small size
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Return the shared HuggingFaceEmbeddings instance.

    On the very first call the model is downloaded / loaded from the local
    cache and stored in the module-level `_embedding_model` variable.
    All subsequent calls return the same object immediately.

    Returns
    -------
    HuggingFaceEmbeddings
        Ready-to-use embedding model that accepts a list of strings and
        returns a list of float vectors.

    Raises
    ------
    RuntimeError
        If the model cannot be loaded (e.g. network error, corrupted cache).
    """
    global _embedding_model

    if _embedding_model is None:
        logger.info(
            "Loading embedding model '%s' for the first time — "
            "this may take a moment on a cold start.",
            EMBEDDING_MODEL_NAME,
        )
        try:
            _embedding_model = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL_NAME,
                # Run inference on CPU; switch to "cuda" if GPU is available
                model_kwargs={"device": "cpu"},
                # Normalise vectors so cosine similarity == dot product
                encode_kwargs={"normalize_embeddings": True},
            )
            logger.info("Embedding model loaded successfully.")
        except Exception as exc:
            logger.error("Failed to load embedding model: %s", exc)
            raise RuntimeError(
                f"Could not initialise embedding model '{EMBEDDING_MODEL_NAME}'. "
                f"Check your internet connection or HuggingFace cache. Details: {exc}"
            ) from exc

    return _embedding_model
