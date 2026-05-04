# ============================================================
# ui/theme.py
# ============================================================
# Custom CSS for the LinguaDoc AI Gradio interface.
# Design system:
#   • Fonts  : Plus Jakarta Sans (headings) + DM Sans (body)
#   • Colors : #3b82f6 blue → #6366f1 indigo gradient primary
#   • Layout : rounded cards with soft shadows on white background
#   • Animations: shimmer loading, hover lift, spin indicator
# ============================================================

CUSTOM_CSS = """
/* ── Google Fonts ────────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@700;800&family=DM+Sans:wght@300;400;500&display=swap');

/* ── Global reset ────────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body, .gradio-container {
    font-family: 'DM Sans', sans-serif !important;
    background: #f0f4ff !important;
    min-height: 100vh;
}

/* ── Main wrapper ────────────────────────────────────────────────── */
.gradio-container > .main {
    padding: 24px !important;
    gap: 20px !important;
}

/* ── Sidebar card ────────────────────────────────────────────────── */
#sidebar-col {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 20px;
    padding: 24px;
    box-shadow: 0 4px 24px rgba(99,102,241,0.07);
}

/* ── Main panel card ─────────────────────────────────────────────── */
#main-col {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 20px;
    padding: 24px;
    box-shadow: 0 4px 24px rgba(99,102,241,0.07);
}

/* ── App header ──────────────────────────────────────────────────── */
#app-header {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 18px;
}

#app-header .title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 26px;
    font-weight: 800;
    background: linear-gradient(135deg, #3b82f6, #6366f1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.2;
}

#app-header .badge {
    font-family: 'DM Sans', sans-serif;
    font-size: 11px;
    font-weight: 500;
    color: #6366f1;
    background: #eef2ff;
    border: 1px solid #c7d2fe;
    border-radius: 999px;
    padding: 4px 12px;
    white-space: nowrap;
    letter-spacing: 0.5px;
}

/* ── Section labels ──────────────────────────────────────────────── */
.section-label {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-bottom: 8px;
}

/* ── Primary button (Index Documents) ───────────────────────────── */
#index-btn {
    background: linear-gradient(135deg, #3b82f6, #6366f1) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 14px !important;
    padding: 10px 20px !important;
    cursor: pointer !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
    box-shadow: 0 4px 14px rgba(99,102,241,0.3) !important;
    width: 100% !important;
}
#index-btn:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 22px rgba(99,102,241,0.4) !important;
}
#index-btn:active { transform: translateY(0) !important; }

/* ── Secondary buttons (export, send) ───────────────────────────── */
#export-txt-btn, #export-pdf-btn {
    background: #f8fafc !important;
    color: #3b82f6 !important;
    border: 1.5px solid #bfdbfe !important;
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    transition: background 0.15s ease, border-color 0.15s ease !important;
}
#export-txt-btn:hover, #export-pdf-btn:hover {
    background: #eff6ff !important;
    border-color: #3b82f6 !important;
}

#send-btn {
    background: linear-gradient(135deg, #3b82f6, #6366f1) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 500 !important;
    font-size: 14px !important;
    height: 52px !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
    box-shadow: 0 4px 14px rgba(99,102,241,0.28) !important;
}
#send-btn:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 20px rgba(99,102,241,0.38) !important;
}

#clear-btn {
    background: #fff1f2 !important;
    color: #e11d48 !important;
    border: 1.5px solid #fecdd3 !important;
    border-radius: 10px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    transition: background 0.15s ease !important;
}
#clear-btn:hover { background: #ffe4e6 !important; }

/* ── File upload zone ────────────────────────────────────────────── */
.upload-container .wrap {
    border: 2px dashed #bfdbfe !important;
    background: #eff6ff !important;
    border-radius: 16px !important;
    transition: border-color 0.2s ease, background 0.2s ease !important;
}
.upload-container .wrap:hover {
    border-color: #3b82f6 !important;
    background: #e0f2fe !important;
}

/* ── Status textbox ──────────────────────────────────────────────── */
#status-box textarea {
    background: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 13px !important;
    color: #64748b !important;
    resize: none !important;
}

/* ── Chatbot area ────────────────────────────────────────────────── */
#chatbot-box {
    background: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 16px !important;
}

/* User bubble */
#chatbot-box .message.user {
    background: linear-gradient(135deg, #3b82f6, #6366f1) !important;
    color: #ffffff !important;
    border-radius: 18px 18px 4px 18px !important;
    box-shadow: 0 2px 10px rgba(99,102,241,0.2) !important;
}

/* Assistant bubble */
#chatbot-box .message.bot {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    color: #1e293b !important;
    border-radius: 18px 18px 18px 4px !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05) !important;
    font-size: 14px !important;
    line-height: 1.7 !important;
}

/* ── Message input ───────────────────────────────────────────────── */
#msg-input textarea {
    border: 1.5px solid #e2e8f0 !important;
    border-radius: 14px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 14px !important;
    padding: 12px 16px !important;
    background: #f8fafc !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    resize: none !important;
}
#msg-input textarea:focus {
    border-color: #3b82f6 !important;
    box-shadow: 0 0 0 3px rgba(59,130,246,0.15) !important;
    background: #ffffff !important;
    outline: none !important;
}

/* ── Language dropdown ───────────────────────────────────────────── */
#lang-dropdown select, #lang-dropdown .wrap-inner {
    border-radius: 10px !important;
    border: 1.5px solid #e2e8f0 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 14px !important;
    background: #f8fafc !important;
}

/* ── Loading box ─────────────────────────────────────────────────── */
#loading-box {
    display: flex;
    align-items: center;
    gap: 12px;
    background: linear-gradient(90deg, #eff6ff, #eef2ff, #eff6ff);
    background-size: 200% 100%;
    animation: shimmer 1.5s infinite linear;
    border-radius: 12px;
    padding: 12px 18px;
    margin-bottom: 10px;
    border: 1px solid #c7d2fe;
}

@keyframes shimmer {
    0%   { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

.spin-svg {
    animation: spin 0.9s linear infinite;
    flex-shrink: 0;
}
@keyframes spin {
    from { transform: rotate(0deg); }
    to   { transform: rotate(360deg); }
}

#loading-box .loading-text {
    font-family: 'DM Sans', sans-serif;
    font-size: 13px;
    font-weight: 500;
    color: #3730a3;
}

/* ── Quick guide panel ───────────────────────────────────────────── */
#quick-guide {
    background: linear-gradient(135deg, #f0f4ff, #f5f3ff);
    border: 1px solid #c7d2fe;
    border-radius: 14px;
    padding: 16px 18px;
    margin-top: 16px;
}
#quick-guide h4 {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: #4338ca;
    margin-bottom: 10px;
    text-transform: uppercase;
    letter-spacing: 0.6px;
}
#quick-guide ol {
    padding-left: 18px;
    margin: 0;
}
#quick-guide li {
    font-family: 'DM Sans', sans-serif;
    font-size: 12.5px;
    color: #4b5563;
    line-height: 1.9;
}

/* ── Hint text ───────────────────────────────────────────────────── */
.hint-text {
    font-family: 'DM Sans', sans-serif;
    font-size: 11.5px;
    color: #94a3b8;
    text-align: right;
    margin-top: 4px;
}

/* ── Scrollbar styling ───────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #f1f5f9; border-radius: 99px; }
::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: #94a3b8; }
"""

# ── HTML fragments ─────────────────────────────────────────────────

HEADER_HTML = """
<div id="app-header">
    <div>
        <div class="title">&#128196; LinguaDoc AI</div>
    </div>
    <span class="badge">RAG &bull; Semantic Search &bull; 30 Languages</span>
</div>
"""

LOADING_HTML = """
<div id="loading-box">
    <svg class="spin-svg" width="20" height="20" viewBox="0 0 24 24" fill="none"
         xmlns="http://www.w3.org/2000/svg">
        <circle cx="12" cy="12" r="10" stroke="#c7d2fe" stroke-width="3"/>
        <path d="M12 2a10 10 0 0 1 10 10" stroke="#6366f1" stroke-width="3"
              stroke-linecap="round"/>
    </svg>
    <span class="loading-text">Thinking... Retrieving context and generating answer</span>
</div>
"""

QUICK_GUIDE_HTML = """
<div id="quick-guide">
    <h4>&#9889; Quick Start Guide</h4>
    <ol>
        <li>Upload one or more <strong>PDF</strong> or <strong>TXT</strong> files</li>
        <li>Click <strong>Index Documents</strong> to build the vector store</li>
        <li>Select your preferred <strong>response language</strong></li>
        <li>Type your question and press <strong>Send</strong></li>
        <li>Download the conversation via <strong>TXT</strong> or <strong>PDF</strong></li>
    </ol>
</div>
"""

HINT_HTML = '<div class="hint-text">Press Shift+Enter for new line &nbsp;|&nbsp; Enter to send</div>'
