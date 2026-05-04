# ============================================================
# app.py — LinguaDoc AI · Entry Point
# ============================================================
# Wires together every module:
#   RAG pipeline  ← loader → vector_store → retriever
#   LLM layer     ← mistral_client (translate + generate)
#   UI layer      ← Gradio Blocks with custom CSS
#   Utilities     ← export (TXT / PDF) + language registry
# ============================================================

# ── MUST be set BEFORE numpy/faiss/torch are imported ───────────────
# Prevents OpenBLAS from spawning too many threads causing OOM on Windows
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import logging
import gradio as gr
from dotenv import load_dotenv


# ── Load .env before any other import that may read env vars ─────────
load_dotenv()
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")

# ── Logging setup ────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("linguadoc")

# ── Project modules ──────────────────────────────────────────────────
from rag.embedder import get_embedding_model
from rag.loader import load_multiple_files
import rag.vector_store as vs
from rag.retriever import retrieve_context
from llm.mistral_client import translate_query, generate_answer
from utils.language import SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE
from utils.export import export_chat_txt, export_chat_pdf
from ui.theme import (
    CUSTOM_CSS,
    HEADER_HTML,
    LOADING_HTML,
    QUICK_GUIDE_HTML,
    HINT_HTML,
)

# ── Pre-warm the embedding model at startup ──────────────────────────
# This prevents the first user query from being slow.
logger.info("Pre-warming embedding model …")
try:
    get_embedding_model()
    logger.info("Embedding model ready.")
except Exception as e:
    logger.error("Embedding model warm-up failed: %s", e)


# ════════════════════════════════════════════════════════════════════
# Backend handlers
# ════════════════════════════════════════════════════════════════════

def index_documents(files) -> str:
    """
    Index uploaded files into the FAISS vector store.

    Called when the user clicks 'Index Documents'.

    Parameters
    ----------
    files : list | None
        List of NamedString / file-like objects from gr.File.

    Returns
    -------
    str
        Status message displayed in the sidebar status box.
    """
    if not files:
        return "⚠️ No files selected. Please upload at least one PDF or TXT file."

    # Gradio passes file objects with a `.name` attribute (temp path)
    file_paths = [f.name if hasattr(f, "name") else str(f) for f in files]
    file_names = [os.path.basename(p) for p in file_paths]

    logger.info("Indexing %d file(s): %s", len(file_paths), file_names)

    try:
        chunks = load_multiple_files(file_paths)
        if not chunks:
            return (
                "❌ No text could be extracted from the uploaded files.\n"
                "Make sure the PDFs are not scanned images."
            )

        vs.build_vector_store(chunks)
        sources = vs.get_doc_sources()
        return (
            f"✅ Indexed {len(chunks)} chunks from {len(sources)} file(s):\n"
            + "\n".join(f"  • {s}" for s in sources)
        )

    except Exception as exc:
        logger.error("Indexing failed: %s", exc)
        return f"❌ Indexing failed: {exc}"


def show_loading():
    """Make the loading indicator visible before the LLM call."""
    return gr.update(visible=True)


def _extract_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("content", "text", "message", "data", "label"):
            if key in value:
                return _extract_text(value[key])
        return " ".join(
            part for part in (_extract_text(v) for v in value.values()) if part
        )
    if isinstance(value, (list, tuple)):
        return " ".join(_extract_text(item) for item in value if _extract_text(item))
    return str(value)


def _normalize_history(history):
    normalized = []
    for item in history or []:
        if isinstance(item, dict):
            if item.get("role") in {"user", "assistant"}:
                text = _extract_text(item.get("content"))
                if text:
                    normalized.append({"role": item["role"], "content": text})
                continue

            if "user" in item or "assistant" in item:
                if "user" in item:
                    text = _extract_text(item["user"])
                    if text:
                        normalized.append({"role": "user", "content": text})
                if "assistant" in item:
                    text = _extract_text(item["assistant"])
                    if text:
                        normalized.append({"role": "assistant", "content": text})
                continue

            if "content" in item:
                text = _extract_text(item["content"])
                if text:
                    normalized.append({"role": "user", "content": text})
                continue

        if isinstance(item, (list, tuple)) and len(item) == 2:
            user_text = _extract_text(item[0])
            assistant_text = _extract_text(item[1])
            if user_text:
                normalized.append({"role": "user", "content": user_text})
            if assistant_text:
                normalized.append({"role": "assistant", "content": assistant_text})

    return normalized


def handle_chat(message: str, history: list, language: str):
    """
    Main RAG + LLM pipeline triggered when the user sends a message.

    Flow
    ----
    1. Validate inputs.
    2. Translate the query into the target language (separate Mistral call).
    3. Retrieve top-5 context chunks from FAISS (deduplicated).
    4. Call Mistral Large with the system prompt + context + history.
    5. Append (user, assistant) turn to history.
    6. Hide the loading indicator.

    Parameters
    ----------
    message : str
        The user's raw input text.
    history : list
        Gradio chatbot history in messages format.
    language : str
        Target response language selected from the dropdown.

    Yields / Returns
    ----------------
    Tuple[str, list, gr.update]
        (cleared input box, updated history, loading indicator hidden)
    """
    if not message or not message.strip():
        yield "", history, gr.update(visible=False)
        return

    if not MISTRAL_API_KEY:
        error_msg = (
            "⚠️ MISTRAL_API_KEY is not set. "
            "Please create a .env file with your key and restart."
        )
        history = history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": error_msg},
        ]
        yield "", history, gr.update(visible=False)
        return

    if not vs.is_ready():
        error_msg = (
            "⚠️ No documents have been indexed yet.\n"
            "Please upload files and click 'Index Documents' first."
        )
        history = history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": error_msg},
        ]
        yield "", history, gr.update(visible=False)
        return

    try:
        # ── Step 1: Translate query → target language ─────────────────
        logger.info("Translating query to %s …", language)
        translated_query = translate_query(message, language)

        # ── Step 2: Retrieve context ──────────────────────────────────
        logger.info("Retrieving context …")
        context_text, source_labels = retrieve_context(translated_query)

        # ── Step 3: Build sliding-window history (last 8 messages) ───
        clean_history = _normalize_history(history)
        windowed_history = clean_history[-8:]

        # ── Step 4: Generate answer ───────────────────────────────────
        logger.info("Generating answer …")
        answer = generate_answer(
            query=translated_query,
            target_language=language,
            context_text=context_text,
            source_labels=source_labels,
            history=windowed_history,
        )

        # ── Step 5: Update history ────────────────────────────────────
        history = history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer},
        ]

        yield "", history, gr.update(visible=False)

    except Exception as exc:
        logger.error("Chat handler error: %s", exc)
        error_reply = (
            f"❌ An error occurred while processing your request:\n{exc}\n\n"
            "Please check the terminal logs for details."
        )
        history = history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": error_reply},
        ]
        yield "", history, gr.update(visible=False)


def handle_export_txt(history):
    """Export chat to TXT and reveal the download component."""
    if not history:
        return gr.update(visible=False, value=None)
    try:
        path = export_chat_txt(history)
        return gr.update(visible=True, value=path)
    except Exception as exc:
        logger.error("TXT export error: %s", exc)
        return gr.update(visible=False, value=None)


def handle_export_pdf(history):
    """Export chat to PDF and reveal the download component."""
    if not history:
        return gr.update(visible=False, value=None)
    try:
        path = export_chat_pdf(history)
        return gr.update(visible=True, value=path)
    except Exception as exc:
        logger.error("PDF export error: %s", exc)
        return gr.update(visible=False, value=None)


# ════════════════════════════════════════════════════════════════════
# Gradio UI
# ════════════════════════════════════════════════════════════════════

with gr.Blocks(css=CUSTOM_CSS, title="LinguaDoc AI") as demo:

    # ── App-wide header (hidden from layout, just for page title) ────
    gr.HTML(HEADER_HTML)

    with gr.Row(equal_height=False):

        # ════════════════════════════════════
        # SIDEBAR  (scale=1)
        # ════════════════════════════════════
        with gr.Column(scale=1, elem_id="sidebar-col"):

            gr.HTML('<div class="section-label">📂 Upload Documents</div>')

            file_input = gr.File(
                file_count="multiple",
                file_types=[".pdf", ".txt"],
                label="PDF / TXT files",
                elem_classes=["upload-container"],
            )

            index_btn = gr.Button(
                "⚡ Index Documents",
                variant="primary",
                elem_id="index-btn",
            )

            status_box = gr.Textbox(
                label="Indexing Status",
                lines=2,
                interactive=False,
                placeholder="Upload files and click Index to begin …",
                elem_id="status-box",
            )

            gr.HTML('<div class="section-label" style="margin-top:16px;">🌐 Response Language</div>')

            lang_dropdown = gr.Dropdown(
                choices=SUPPORTED_LANGUAGES,
                value=DEFAULT_LANGUAGE,
                label="",
                elem_id="lang-dropdown",
            )

            gr.HTML('<div class="section-label" style="margin-top:16px;">💾 Export Chat</div>')

            with gr.Row():
                export_txt_btn = gr.Button(
                    "⬇ TXT",
                    variant="secondary",
                    elem_id="export-txt-btn",
                )
                export_pdf_btn = gr.Button(
                    "⬇ PDF",
                    variant="secondary",
                    elem_id="export-pdf-btn",
                )

            download_file = gr.File(
                label="Download Ready",
                visible=False,
                interactive=False,
            )

            gr.HTML(QUICK_GUIDE_HTML)

        # ════════════════════════════════════
        # MAIN PANEL  (scale=2)
        # ════════════════════════════════════
        with gr.Column(scale=2, elem_id="main-col"):

            # Loading indicator — hidden by default, shown during LLM call
            loading_indicator = gr.HTML(
                value=LOADING_HTML,
                visible=False,
                elem_id="loading-indicator",
            )

            chatbot = gr.Chatbot(
                value=[],
                height=460,
                type="messages",
                label="",
                show_label=False,
                allow_tags=False,
                avatar_images=(None, None),
                elem_id="chatbot-box",
            )

            with gr.Row():
                msg_input = gr.Textbox(
                    placeholder="Ask anything about your documents …",
                    lines=2,
                    max_lines=5,
                    scale=5,
                    show_label=False,
                    elem_id="msg-input",
                )
                send_btn = gr.Button(
                    "Send ➤",
                    scale=1,
                    variant="primary",
                    elem_id="send-btn",
                )

            with gr.Row():
                clear_btn = gr.Button(
                    "🗑 Clear Chat",
                    variant="secondary",
                    elem_id="clear-btn",
                )
                gr.HTML(HINT_HTML)

    # ════════════════════════════════════════════════════════════════
    # Event wiring
    # ════════════════════════════════════════════════════════════════

    # Index documents
    index_btn.click(
        fn=index_documents,
        inputs=[file_input],
        outputs=[status_box],
    )

    # Send via button — show loader first, then run chat
    send_btn.click(
        fn=show_loading,
        inputs=None,
        outputs=[loading_indicator],
    ).then(
        fn=handle_chat,
        inputs=[msg_input, chatbot, lang_dropdown],
        outputs=[msg_input, chatbot, loading_indicator],
    )

    # Send via Enter key
    msg_input.submit(
        fn=show_loading,
        inputs=None,
        outputs=[loading_indicator],
    ).then(
        fn=handle_chat,
        inputs=[msg_input, chatbot, lang_dropdown],
        outputs=[msg_input, chatbot, loading_indicator],
    )

    # Export handlers
    export_txt_btn.click(
        fn=handle_export_txt,
        inputs=[chatbot],
        outputs=[download_file],
    )

    export_pdf_btn.click(
        fn=handle_export_pdf,
        inputs=[chatbot],
        outputs=[download_file],
    )

    # Clear chat history
    clear_btn.click(
        fn=lambda: [],
        inputs=None,
        outputs=[chatbot],
    )


# ════════════════════════════════════════════════════════════════════
# Launch
# ════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    logger.info("Starting LinguaDoc AI …")
    demo.launch(share=False, debug=True)
