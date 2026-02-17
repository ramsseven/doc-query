# PDF RAG System

> **🆕 NEW: React + FastAPI Version Available!**  
> This README covers the original Streamlit version. For the modern React frontend with FastAPI backend, see [README_REACT.md](README_REACT.md) or [QUICKSTART.md](QUICKSTART.md).

AI-powered question-answering for large PDF documents using **LangChain** + **LM Studio** + **ChromaDB**.

---

## Stack

| Component | Tool | LangChain Class |
|-----------|------|-----------------|
| Package manager | `uv` | — |
| PDF loading | PyMuPDF | `PyMuPDFLoader` |
| Text splitting | LangChain | `RecursiveCharacterTextSplitter` |
| Embedding model | `all-MiniLM-L6-v2` | `HuggingFaceEmbeddings` |
| Vector database | ChromaDB | `Chroma` |
| LLM (local) | LM Studio | `ChatOpenAI` (→ localhost) |
| QA chain | LangChain | `ConversationalRetrievalChain` |
| Memory | LangChain | `ConversationBufferMemory` |
| Chat UI | Streamlit | — |

---

## How LangChain Connects Everything

```
PDF file
  │
  ▼
PyMuPDFLoader               (LangChain) loads pages as Documents
  │
  ▼
RecursiveCharacterTextSplitter  (LangChain) splits into chunks
  │                               metadata (page, source) auto-attached
  ▼
HuggingFaceEmbeddings       (LangChain) wraps all-MiniLM-L6-v2
  │                               runs locally, no server needed
  ▼
Chroma.from_documents()     (LangChain) embeds + stores in ChromaDB
  │
  │  ← at query time ─────────────────────────────────────────
  ▼
ConversationalRetrievalChain    (LangChain) one .invoke() call does:
  ├── 1. embed question      (all-MiniLM-L6-v2)
  ├── 2. search ChromaDB     (top-5 similar chunks)
  ├── 3. build prompt        (context + question + chat history)
  ├── 4. call LM Studio      (localhost:1234)
  └── 5. return answer + sources
```

---

## Prerequisites

### 1. Install UV

**macOS / Linux**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell)**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Verify**
```bash
uv --version
```

---

### 2. Install and Configure LM Studio

1. Download from https://lmstudio.ai
2. Open LM Studio → **Search** tab → download a model:
   - `Mistral 7B Instruct` — recommended (8GB RAM)
   - `Llama 3.1 8B Instruct` — strong reasoning (8GB RAM)
   - `Phi-3 Mini Instruct` — lightweight (4GB RAM)
3. Go to **Local Server** tab (`<->` icon)
4. Select your downloaded model
5. Click **Start Server**
6. Server runs at `http://localhost:1234/v1`

> Keep LM Studio open and server running whenever you use the app.

---

## Project Setup

### Step 1 — Initialise UV project

```bash
mkdir pdf-rag-system
cd pdf-rag-system
uv init
uv python pin 3.11
```

### Step 2 — Create virtual environment

```bash
uv venv
```

Activate if needed:
```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### Step 3 — Install dependencies

```bash
uv add \
  langchain \
  langchain-community \
  langchain-text-splitters \
  langchain-huggingface \
  langchain-openai \
  langchain-chroma \
  sentence-transformers \
  PyMuPDF \
  chromadb \
  openai \
  streamlit \
  python-dotenv \
  PyYAML \
  numpy \
  pandas \
  tqdm \
  pytest
```

Or from requirements.txt:
```bash
uv add -r requirements.txt
```

### Step 4 — Configure environment

```bash
cp .env.example .env
```

`.env` contents (LM Studio needs no real API key):
```bash
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_API_KEY=lm-studio
LM_STUDIO_MODEL=local-model
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Step 5 — Add your PDF

```bash
cp /path/to/your/document.pdf data/pdfs/
```

### Step 6 — Build the vector database

```bash
uv run python scripts/setup_db.py
```

Specific PDF:
```bash
uv run python scripts/setup_db.py --pdf data/pdfs/your_doc.pdf
```

Force re-index:
```bash
uv run python scripts/setup_db.py --force
```

Expected output:
```
[INFO] Starting PDF RAG System Setup...
📄 Found 1 PDF(s) to process
⚙️  Initialising LangChain components...
📖 Processing: your_document.pdf
   Total Chunks      : 842
   Total Pages       : 350
💾 Embedding 842 chunks and storing in ChromaDB...
[OK] SETUP COMPLETE!
```

### Step 7 — Start LM Studio server

Open LM Studio → Local Server tab → Start Server.

### Step 8 — Launch the app

```bash
uv run streamlit run app/streamlit_app.py
```

Open browser at: **http://localhost:8501**

---

## Daily Usage

```bash
# 1. Start LM Studio server (in LM Studio UI)

# 2. Start the app
uv run streamlit run app/streamlit_app.py
```

---

## Utility Scripts

```bash
# Clear vector DB only
uv run python scripts/clear_db.py

# Clear everything
uv run python scripts/clear_db.py --all --yes

# Re-index after clearing
uv run python scripts/setup_db.py
```

---

## Project Structure

```
pdf-rag-system/
├── README.md
├── requirements.txt
├── pyproject.toml
├── .python-version          # 3.11 (pinned by uv)
├── .env
├── .env.example
├── config.yaml
│
├── data/
│   ├── pdfs/                # ← place your PDFs here
│   ├── processed/           # auto: chunk metadata JSON
│   └── embeddings/          # auto: embedding cache
│
├── vector_db/
│   └── chroma_db/           # auto: ChromaDB storage
│
├── src/
│   ├── config.py            # YAML + .env loader
│   ├── utils.py             # logging, validation, helpers
│   ├── pdf_processor.py     # LangChain: PyMuPDFLoader + text splitter
│   ├── embeddings.py        # LangChain: HuggingFaceEmbeddings (MiniLM)
│   ├── vector_store.py      # LangChain: Chroma vector store
│   ├── retriever.py         # LangChain: VectorStoreRetriever
│   └── llm_handler.py       # LangChain: ChatOpenAI + QA chains + memory
│
├── app/
│   └── streamlit_app.py     # Chat UI
│
├── scripts/
│   ├── setup_db.py          # Build vector DB (run once)
│   └── clear_db.py          # Reset DB / files
│
└── logs/
    └── app.log
```

---

## LangChain Components Used

| File | LangChain Class | Purpose |
|------|----------------|---------|
| `pdf_processor.py` | `PyMuPDFLoader` | Load PDF pages as Documents |
| `pdf_processor.py` | `RecursiveCharacterTextSplitter` | Split pages into chunks |
| `embeddings.py` | `HuggingFaceEmbeddings` | Wrap all-MiniLM-L6-v2 |
| `vector_store.py` | `Chroma` | Store/retrieve vectors |
| `llm_handler.py` | `ChatOpenAI` | Connect to LM Studio |
| `llm_handler.py` | `RetrievalQA` | Single-turn Q&A chain |
| `llm_handler.py` | `ConversationalRetrievalChain` | Multi-turn chat chain |
| `llm_handler.py` | `ConversationBufferMemory` | Chat history memory |
| `llm_handler.py` | `PromptTemplate` | Structured prompts |

---

## Troubleshooting

**LM Studio not responding**
- Check LM Studio is open and server is started on port `1234`
- Verify: `curl http://localhost:1234/v1/models`

**`ModuleNotFoundError: langchain_huggingface`**
```bash
uv add langchain-huggingface
```

**`ModuleNotFoundError: langchain_chroma`**
```bash
uv add langchain-chroma
```

**`Collection not found` on app start**
- Run `uv run python scripts/setup_db.py` before launching the app

**Slow first run**
- `all-MiniLM-L6-v2` (~80MB) downloads from HuggingFace on first use
- Cached locally after that — subsequent runs are instant

**Out of memory**
- Reduce `chunk_size` in `config.yaml` (try `500`)
- Use a smaller LM Studio model (e.g. `phi-3-mini`)
