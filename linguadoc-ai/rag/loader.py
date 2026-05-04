# ============================================================
# rag/loader.py
# ============================================================
# Responsible for:
#   1. Detecting the file type (.pdf / .txt)
#   2. Loading raw text via the appropriate LangChain loader
#   3. Splitting the text into overlapping chunks
#   4. Attaching source_file metadata to every chunk
# ============================================================

import os
import logging
from typing import List

from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Splitter configuration
# ---------------------------------------------------------------------------
# chunk_size  = maximum characters per chunk
# chunk_overlap = how many characters the next chunk "re-reads" from the
#                 previous one — preserves sentence continuity across splits
# ---------------------------------------------------------------------------
_text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
    length_function=len,
    # Natural splitting hierarchy: paragraphs → sentences → words → chars
    separators=["\n\n", "\n", ". ", " ", ""],
)


def load_and_split(file_path: str) -> List[Document]:
    """
    Load a PDF or TXT file and return a list of chunked ``Document`` objects.

    Each returned ``Document`` has the following metadata keys:
    - ``source_file`` : the original filename (basename only)
    - ``source``      : full path (added automatically by LangChain loaders)
    - ``page``        : page number where available (PDF only)

    Parameters
    ----------
    file_path : str
        Absolute path to the file to be loaded.

    Returns
    -------
    List[Document]
        Chunked documents ready for embedding and indexing.

    Raises
    ------
    ValueError
        If the file extension is not ``.pdf`` or ``.txt``.
    RuntimeError
        If any loading or splitting step fails unexpectedly.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[-1].lower()
    filename = os.path.basename(file_path)

    logger.info("Loading file '%s' (type=%s)", filename, ext)

    try:
        # ── Select loader based on extension ──────────────────────────────
        if ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif ext == ".txt":
            # autodetect encoding so non-ASCII documents still load cleanly
            loader = TextLoader(file_path, autodetect_encoding=True)
        else:
            raise ValueError(
                f"Unsupported file type '{ext}'. "
                "Only .pdf and .txt files are accepted."
            )

        # ── Load raw documents ────────────────────────────────────────────
        raw_docs: List[Document] = loader.load()
        logger.info(
            "Loaded %d page(s)/section(s) from '%s'.", len(raw_docs), filename
        )

        # ── Split into chunks ─────────────────────────────────────────────
        chunks: List[Document] = _text_splitter.split_documents(raw_docs)
        logger.info(
            "Split '%s' into %d chunks.", filename, len(chunks)
        )

        # ── Attach custom metadata to every chunk ─────────────────────────
        for chunk in chunks:
            # Keep original page info from PyPDFLoader if present,
            # otherwise default to 0 so downstream code never KeyErrors.
            chunk.metadata.setdefault("page", 0)
            # Human-friendly filename without the full path
            chunk.metadata["source_file"] = filename

        return chunks

    except (ValueError, FileNotFoundError):
        # Re-raise user-facing errors without wrapping them
        raise
    except Exception as exc:
        logger.error("Failed to load '%s': %s", filename, exc)
        raise RuntimeError(
            f"An unexpected error occurred while loading '{filename}': {exc}"
        ) from exc


def load_multiple_files(file_paths: List[str]) -> List[Document]:
    """
    Convenience wrapper that loads and splits multiple files,
    accumulating all chunks into a single flat list.

    Files that fail to load are logged and skipped so one bad file
    does not block the rest from being indexed.

    Parameters
    ----------
    file_paths : List[str]
        List of absolute paths to files to load.

    Returns
    -------
    List[Document]
        Combined list of chunks from all successfully loaded files.
    """
    all_chunks: List[Document] = []
    for path in file_paths:
        try:
            chunks = load_and_split(path)
            all_chunks.extend(chunks)
        except Exception as exc:
            logger.warning("Skipping '%s' due to error: %s", path, exc)
    return all_chunks
