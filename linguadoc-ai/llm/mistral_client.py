# ============================================================
# llm/mistral_client.py
# ============================================================
# Wrapper around the Mistral API accessed via the OpenAI-compatible SDK.
#
# Two public functions are exposed:
#   • translate_query()  — translate the user's question into the target lang
#   • generate_answer()  — build the full RAG prompt and call Mistral
#
# Both functions implement:
#   • Sliding-window conversation history (last 8 messages)
#   • try/except error handling with informative messages
# ============================================================

import os
import logging
from typing import List, Dict

import openai

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# API client initialisation
# ---------------------------------------------------------------------------
# We load the key at import time so the module fails fast if the key is absent.
# ---------------------------------------------------------------------------
_API_KEY = os.getenv("MISTRAL_API_KEY", "")
if not _API_KEY:
    logger.warning(
        "MISTRAL_API_KEY is not set. Calls to Mistral will fail. "
        "Create a .env file with MISTRAL_API_KEY=<your_key>."
    )

_client = openai.OpenAI(
    api_key=_API_KEY,
    base_url="https://api.mistral.ai/v1",
)

# Model & generation parameters
MODEL_NAME = "mistral-large-latest"
TEMPERATURE = 0.4
MAX_TOKENS = 4096

# Number of previous conversation turns sent to the model (sliding window)
HISTORY_WINDOW = 8


# ---------------------------------------------------------------------------
# Helper: build the system prompt
# ---------------------------------------------------------------------------
def _build_system_prompt(
    target_language: str,
    context_text: str,
    source_labels: List[str],
) -> str:
    """
    Assemble the full system prompt following the LinguaDoc AI spec.

    Parameters
    ----------
    target_language : str
        Human-readable language name (e.g. "Indonesian", "French").
    context_text : str
        Pre-formatted document context returned by the retriever.
    source_labels : List[str]
        Human-readable source references for citation.

    Returns
    -------
    str
        Complete system prompt string.
    """
    sources_display = "\n".join(f"  • {lbl}" for lbl in source_labels) if source_labels else "  • (no sources retrieved)"

    prompt = f"""[LANGUAGE ENFORCEMENT: {target_language.upper()}]

You are LinguaDoc AI, an expert document analyst and multilingual assistant.
Your ONLY job is to answer questions strictly based on the document context provided below.

══════════════════════════════════════════════════════════════
STRICT GROUNDING RULES — MUST FOLLOW WITHOUT EXCEPTION
══════════════════════════════════════════════════════════════
1. You MUST answer ONLY from the DOCUMENT CONTEXT section below.
2. You are STRICTLY FORBIDDEN from using any external knowledge, world facts,
   or information not explicitly present in the documents.
3. If the answer is not found in the documents, say clearly:
   "Informasi ini tidak tersedia dalam dokumen yang diunggah." (or equivalent in {target_language}).
4. NEVER make up, infer, or extrapolate beyond what the documents say.

══════════════════════════════════════════════════════════════
ANSWER FORMAT — MANDATORY STRUCTURE
══════════════════════════════════════════════════════════════
Your answer MUST follow this exact structure:

**📄 Sumber Dokumen / Document Sources:**
{sources_display}

**🔍 Ringkasan / Summary:**
Write 3-4 paragraphs summarising the relevant information from the documents.
Each paragraph must cite the source file and page number (e.g., [File: report.pdf | Hal. 3]).

**📌 Key Points:**
List exactly 3 to 5 bullet points capturing the most important facts:
- Point 1 (cite source)
- Point 2 (cite source)
- Point 3 (cite source)

**💡 Analisis / Insight:**
Provide 1-2 paragraphs of analytical insight derived purely from the document content.
Explain implications, patterns, or connections visible in the documents.

══════════════════════════════════════════════════════════════
LANGUAGE RULES — CRITICAL
══════════════════════════════════════════════════════════════
- You MUST write your ENTIRE response in {target_language} ONLY.
- Do NOT use any other language anywhere in your response.
- Do NOT use emoji anywhere in your response.
- Answer in {target_language} ONLY. No emoji.

══════════════════════════════════════════════════════════════
DOCUMENT CONTEXT
══════════════════════════════════════════════════════════════
{context_text if context_text.strip() else "(No document context available. Ask the user to upload and index documents first.)"}
"""
    return prompt


# ---------------------------------------------------------------------------
# Public function 1: translate_query
# ---------------------------------------------------------------------------
def translate_query(query: str, target_language: str) -> str:
    """
    Translate the user's question into the target language using Mistral.

    Uses a dedicated low-temperature call so the translation is deterministic
    and does not contaminate the main conversation history.

    Parameters
    ----------
    query : str
        The original user question in any language.
    target_language : str
        The language to translate into (e.g. "French").

    Returns
    -------
    str
        Translated question, or the original query if translation fails.
    """
    if not _API_KEY:
        logger.warning("No API key — skipping translation, returning original query.")
        return query

    translate_prompt = (
        f"Translate the following text into {target_language}. "
        f"Return ONLY the translated text, nothing else. "
        f"No explanation, no preamble, no quotation marks.\n\n"
        f"Text: {query}"
    )

    try:
        response = _client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": translate_prompt}],
            temperature=0,       # Fully deterministic translation
            max_tokens=300,
        )
        translated = response.choices[0].message.content.strip()
        logger.debug("Translated query: '%s' → '%s'", query[:60], translated[:60])
        return translated

    except Exception as exc:
        logger.warning(
            "Translation failed (%s). Using original query instead.", exc
        )
        return query  # Graceful fallback: answer in original language


# ---------------------------------------------------------------------------
# Public function 2: generate_answer
# ---------------------------------------------------------------------------
def generate_answer(
    query: str,
    target_language: str,
    context_text: str,
    source_labels: List[str],
    history: List[Dict],
) -> str:
    """
    Generate a grounded, multilingual answer using Mistral Large.

    Flow:
    1. Build the system prompt (with language enforcement + document context).
    2. Extract the last HISTORY_WINDOW messages from history (sliding window).
    3. Call the Mistral API and return the assistant's reply.

    Parameters
    ----------
    query : str
        The user's question (already translated to target language).
    target_language : str
        Human-readable target language name.
    context_text : str
        Formatted document context from the retriever.
    source_labels : List[str]
        Source references for citation in the system prompt.
    history : List[Dict]
        Conversation history in ``{"role": "...", "content": "..."}`` format.

    Returns
    -------
    str
        The assistant's final answer string.

    Raises
    ------
    RuntimeError
        If the API call fails for any reason.
    """
    if not _API_KEY:
        return (
            "⚠️ MISTRAL_API_KEY is not configured. "
            "Please add it to your .env file and restart the application."
        )

    # ── Sliding-window history ─────────────────────────────────────────────
    # Keep only the last HISTORY_WINDOW messages (user + assistant alternating)
    windowed_history = history[-(HISTORY_WINDOW):]

    # ── Assemble the message list ──────────────────────────────────────────
    system_prompt = _build_system_prompt(target_language, context_text, source_labels)

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(windowed_history)
    messages.append({"role": "user", "content": query})

    logger.info(
        "Calling Mistral API — model=%s, lang=%s, history_len=%d, context_chars=%d",
        MODEL_NAME, target_language, len(windowed_history), len(context_text),
    )

    try:
        response = _client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
        )
        answer = response.choices[0].message.content.strip()
        logger.info("Mistral responded with %d characters.", len(answer))
        return answer

    except openai.AuthenticationError:
        msg = (
            "Authentication failed. Your MISTRAL_API_KEY may be invalid or expired. "
            "Please check your .env file."
        )
        logger.error(msg)
        return f"⚠️ {msg}"

    except openai.RateLimitError:
        msg = (
            "Rate limit reached on the Mistral API. "
            "Please wait a moment and try again."
        )
        logger.warning(msg)
        return f"⚠️ {msg}"

    except openai.APIConnectionError as exc:
        msg = f"Could not connect to the Mistral API: {exc}"
        logger.error(msg)
        return f"⚠️ {msg}"

    except Exception as exc:
        msg = f"An unexpected error occurred while calling Mistral: {exc}"
        logger.error(msg)
        raise RuntimeError(msg) from exc
