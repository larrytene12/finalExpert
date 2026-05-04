# ============================================================
# utils/export.py
# ============================================================
# export_chat_txt  -> plain-text file
# export_chat_pdf  -> coloured PDF via fpdf2 (falls back to TXT)
# ============================================================

import os
import logging
import tempfile
from datetime import datetime
from typing import List

logger = logging.getLogger(__name__)
TMP_DIR = tempfile.gettempdir()


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _flatten_history(history: List) -> List[dict]:
    """Normalise Gradio history to list of {role, content} dicts."""
    flat = []
    for entry in history:
        if isinstance(entry, dict):
            flat.append(entry)
        elif isinstance(entry, (list, tuple)) and len(entry) == 2:
            user_msg, assistant_msg = entry
            if user_msg:
                flat.append({"role": "user", "content": user_msg})
            if assistant_msg:
                flat.append({"role": "assistant", "content": assistant_msg})
    return flat


def export_chat_txt(history: List) -> str:
    """Export chat history to a plain-text file. Returns the file path."""
    flat = _flatten_history(history)
    ts = _timestamp()
    file_path = os.path.join(TMP_DIR, f"chat_export_{ts}.txt")

    try:
        lines = []
        lines.append("==============================================")
        lines.append("       LinguaDoc AI -- Chat Export")
        lines.append("==============================================")
        lines.append(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        for msg in flat:
            role = msg.get("role", "unknown").upper()
            content = msg.get("content", "")
            lines.append("=" * 50)
            lines.append(f"{role}:")
            lines.append(content)
            lines.append("")
            lines.append("-" * 50)
            lines.append("")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info("TXT export saved: %s", file_path)
        return file_path

    except Exception as exc:
        logger.error("TXT export failed: %s", exc)
        raise RuntimeError(f"Failed to export chat as TXT: {exc}") from exc


def export_chat_pdf(history: List) -> str:
    """
    Export chat history to a coloured PDF.
    USER blocks: light blue RGB(230,240,255)
    ASSISTANT blocks: light green RGB(240,255,240)
    Falls back to TXT on any error.
    """
    flat = _flatten_history(history)
    ts = _timestamp()
    file_path = os.path.join(TMP_DIR, f"chat_export_{ts}.pdf")

    try:
        from fpdf import FPDF  # type: ignore

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # Header
        pdf.set_font("Helvetica", style="B", size=16)
        pdf.set_text_color(30, 64, 175)
        pdf.cell(0, 10, "LinguaDoc AI - Chat Export", new_x="LMARGIN", new_y="NEXT", align="C")
        pdf.set_font("Helvetica", size=9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(
            0, 8,
            f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            new_x="LMARGIN", new_y="NEXT", align="C",
        )
        pdf.ln(4)

        for msg in flat:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            # latin-1 safe encoding
            safe_content = content.encode("latin-1", errors="replace").decode("latin-1")

            if role == "user":
                pdf.set_fill_color(230, 240, 255)
                pdf.set_text_color(30, 64, 175)
                label = "USER"
            else:
                pdf.set_fill_color(240, 255, 240)
                pdf.set_text_color(6, 95, 70)
                label = "ASSISTANT"

            pdf.set_font("Helvetica", style="B", size=10)
            pdf.cell(0, 8, label, new_x="LMARGIN", new_y="NEXT", fill=True)
            pdf.set_text_color(30, 30, 30)
            pdf.set_font("Helvetica", size=10)
            pdf.set_fill_color(255, 255, 255)
            pdf.multi_cell(0, 6, safe_content, fill=True)
            pdf.ln(3)
            pdf.set_draw_color(200, 200, 200)
            pdf.line(pdf.get_x(), pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
            pdf.ln(4)

        pdf.output(file_path)
        logger.info("PDF export saved: %s", file_path)
        return file_path

    except ImportError:
        logger.warning("fpdf2 not installed -- falling back to TXT export.")
        return export_chat_txt(history)
    except Exception as exc:
        logger.error("PDF export failed (%s) -- falling back to TXT.", exc)
        return export_chat_txt(history)
