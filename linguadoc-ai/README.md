# 📄 LinguaDoc AI

> **A production-ready multilingual RAG chatbot** — upload PDF/TXT documents, ask questions in any language, get grounded answers powered by Mistral Large + FAISS semantic search.

---

## ✨ Features

| Feature | Details |
|---|---|
| 📂 Document Upload | PDF and TXT files (multiple at once) |
| 🧠 Semantic Search | FAISS vector store with multilingual embeddings |
| 💬 30 Languages | Ask and receive answers in 30 world languages |
| 🤖 Mistral Large | `mistral-large-latest` via OpenAI-compatible API |
| 🔍 Grounded Answers | Strictly citation-based — no hallucination |
| 💾 Export | Download chat history as TXT or PDF |
| 🎨 Modern UI | Gradio Blocks with custom CSS, animations, glassmorphism |

---

## 🗂 Project Structure

```
linguadoc-ai/
├── app.py                  ← Entry point (Gradio UI + all wiring)
├── rag/
│   ├── __init__.py
│   ├── loader.py           ← PDF/TXT loading & chunking
│   ├── embedder.py         ← Singleton multilingual embedding model
│   ├── vector_store.py     ← FAISS index management
│   └── retriever.py        ← Semantic search & context assembly
├── llm/
│   ├── __init__.py
│   └── mistral_client.py   ← Mistral API wrapper (translate + generate)
├── utils/
│   ├── __init__.py
│   ├── export.py           ← TXT and PDF chat export
│   └── language.py         ← 30 supported languages registry
├── ui/
│   ├── __init__.py
│   └── theme.py            ← Custom CSS + HTML fragments
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Tech Stack

| Layer | Technology |
|---|---|
| UI | Gradio 5.50.0 |
| Embeddings | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| Vector Store | FAISS (faiss-cpu) |
| LLM | Mistral Large (`mistral-large-latest`) via OpenAI SDK |
| Document Loading | LangChain (PyPDFLoader, TextLoader) |
| Text Splitting | RecursiveCharacterTextSplitter (chunk=1000, overlap=150) |
| PDF Export | fpdf2 |
| Config | python-dotenv |

---

## 🚀 Installation

### 1. Clone / open the project

```bash
cd linguadoc-ai
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your API key

```bash
# Copy the example file
cp .env.example .env

# Open .env and paste your Mistral API key
# MISTRAL_API_KEY=sk-...
```

Get your free Mistral API key at → [https://console.mistral.ai](https://console.mistral.ai)

### 5. Run the application

```bash
python app.py
```

The Gradio interface opens at **http://localhost:7860** and a public share link is printed in the terminal.

---

## 🧭 How to Use

1. **Upload** — drag-and-drop or click to upload one or more `.pdf` / `.txt` files in the sidebar.
2. **Index** — click **⚡ Index Documents**. Wait for the status box to confirm how many chunks were indexed.
3. **Select Language** — choose your preferred response language from the dropdown (default: Indonesian).
4. **Ask** — type your question in the chat box. Press **Enter** or click **Send ➤**.
5. **Export** — download the full conversation as **TXT** or **PDF** with the sidebar buttons.

---

## 🌐 Supported Languages (30)

Indonesian · English · Arabic · Japanese · French · Spanish · Portuguese · German ·
Chinese (Simplified) · Chinese (Traditional) · Korean · Italian · Dutch · Russian ·
Turkish · Hindi · Bengali · Urdu · Persian · Thai · Vietnamese · Polish · Swedish ·
Norwegian · Danish · Finnish · Greek · Hebrew · Malay · Swahili

---

## 🧠 RAG Pipeline (How It Works)

```
User Question
     │
     ▼
┌─────────────────────────┐
│  translate_query()      │  Mistral call: translate to target language
│  (temperature=0)        │  (deterministic, max_tokens=300)
└─────────────┬───────────┘
              │ translated query
              ▼
┌─────────────────────────┐
│  retrieve_context()     │  FAISS similarity_search_with_score(k=5)
│  (rag/retriever.py)     │  → deduplicate by (source_file, page)
└─────────────┬───────────┘
              │ context_text + source_labels
              ▼
┌─────────────────────────┐
│  generate_answer()      │  Mistral Large call
│  (llm/mistral_client)   │  system_prompt + last-8 history + query
│  temp=0.4, max=4096     │
└─────────────┬───────────┘
              │ grounded answer
              ▼
         Chatbot UI
```

---

## 🔐 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `MISTRAL_API_KEY` | ✅ Yes | Your Mistral API key from console.mistral.ai |

---

## 📋 Quality Checklist

- [x] Embedding model initialised **once** at startup (singleton)
- [x] `vector_store` is `None` until documents are indexed
- [x] `try/except` on every public function
- [x] Source deduplication by `(source_file, page)` in retriever
- [x] Sliding window: only last **8 messages** sent to Mistral
- [x] `MISTRAL_API_KEY` loaded from `.env`, never hardcoded
- [x] All `__init__.py` files present
- [x] `demo.launch(share=True, debug=True)` in `app.py`
- [x] Loading spinner shown before LLM call, hidden after
- [x] Export files use timestamp to prevent overwrites

---

## 📄 License

MIT — free to use, modify, and distribute.

---

*Built with ❤️ using Gradio · LangChain · FAISS · Mistral AI*
