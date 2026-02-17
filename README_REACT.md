# PDF RAG System - React + FastAPI

AI-powered question-answering for large PDF documents using **React** + **FastAPI** + **LangChain** + **LM Studio** + **ChromaDB**.

---

## Architecture

### Frontend (React)
- Modern React UI with Vite
- Chat interface for querying documents
- PDF upload with drag & drop
- Real-time status monitoring
- Source citations display

### Backend (FastAPI)
- RESTful API endpoints
- PDF processing and embedding
- Vector database management
- RAG query handling
- CORS enabled for frontend

---

## Stack

| Component | Tool | Framework/Library |
|-----------|------|-------------------|
| Frontend | React 18 | Vite |
| Backend | FastAPI | Python 3.11 |
| Package manager | `uv` | — |
| PDF loading | PyMuPDF | LangChain `PyMuPDFLoader` |
| Text splitting | LangChain | `RecursiveCharacterTextSplitter` |
| Embedding model | `all-MiniLM-L6-v2` | `HuggingFaceEmbeddings` |
| Vector database | ChromaDB | LangChain `Chroma` |
| LLM (local) | LM Studio | `ChatOpenAI` |
| QA chain | LangChain | `ConversationalRetrievalChain` |

---

## Prerequisites

### 1. Install UV

**Windows (PowerShell)**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Verify**
```bash
uv --version
```

---

### 2. Install Node.js

Download and install from https://nodejs.org (v18 or higher)

**Verify**
```bash
node --version
npm --version
```

---

### 3. Install and Configure LM Studio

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

### Step 1 — Clone/Setup Project

```bash
cd c:\rpa-poc\ai_2026\doc_rag
```

### Step 2 — Create Python virtual environment

```bash
uv venv
```

Activate:
```powershell
# Windows
.venv\Scripts\activate
```

### Step 3 — Install Python dependencies

```bash
uv pip install -r requirements.txt
```

### Step 4 — Install React dependencies

```bash
cd frontend
npm install
cd ..
```

### Step 5 — Configure environment

```bash
copy .env.example .env
```

`.env` contents:
```bash
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_API_KEY=lm-studio
LM_STUDIO_MODEL=local-model
EMBEDDING_MODEL=all-MiniLM-L6-v2
API_HOST=0.0.0.0
API_PORT=8000
```

---

## Running the Application

### Option 1: Using Scripts (Recommended)

**Terminal 1 - Start Backend API**
```bash
start_backend.bat
```

**Terminal 2 - Start Frontend**
```bash
start_frontend.bat
```

### Option 2: Manual Start

**Terminal 1 - Backend**
```bash
uv run uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Frontend**
```bash
cd frontend
npm run dev
```

### Access the Application

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs (Swagger UI)

---

## API Endpoints

### Status & Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API information |
| GET | `/health` | Health check |
| GET | `/status` | System status (DB, LM Studio, PDFs) |

### PDF Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload and process PDF |
| GET | `/pdfs` | List uploaded PDFs |
| POST | `/clear` | Clear database/data |

### Query

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/query` | Query documents (RAG) |

### Example API Usage

**Upload PDF**
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf"
```

**Query Documents**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is this document about?",
    "chat_history": [],
    "use_conversation": true
  }'
```

---

## Usage Workflow

### 1. Start the servers

- Start LM Studio server
- Start FastAPI backend (`start_backend.bat`)
- Start React frontend (`start_frontend.bat`)

### 2. Upload PDFs

- Go to **Upload PDFs** tab
- Drag & drop PDF files or click to browse
- Click **Upload & Process**
- Wait for processing to complete

### 3. Chat with Documents

- Go to **Chat** tab
- Type your question
- View AI response with source citations
- Continue conversation with context

### 4. View Sources

- Click on "X sources" button under AI responses
- See relevant document excerpts
- View page numbers and source files

---

## Project Structure

```
pdf-rag-system/
├── README.md
├── requirements.txt
├── pyproject.toml
├── .env
├── .env.example
├── config.yaml
├── start_backend.bat        # Start FastAPI server
├── start_frontend.bat       # Start React dev server
│
├── api/                     # ← NEW: FastAPI Backend
│   ├── __init__.py
│   ├── main.py              # FastAPI app & endpoints
│   └── models.py            # Pydantic models
│
├── frontend/                # ← NEW: React Frontend
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── api/
│   │   │   └── client.js    # API client
│   │   └── components/
│   │       ├── ChatInterface.jsx
│   │       ├── PDFUpload.jsx
│   │       └── StatusBar.jsx
│   └── node_modules/
│
├── data/
│   ├── pdfs/                # ← Upload PDFs via UI
│   ├── processed/
│   └── embeddings/
│
├── vector_db/
│   └── chroma_db/
│
├── src/                     # Core RAG logic
│   ├── config.py
│   ├── utils.py
│   ├── pdf_processor.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── retriever.py
│   └── llm_handler.py
│
├── app/
│   └── streamlit_app.py     # Legacy Streamlit UI (optional)
│
├── scripts/
│   ├── setup_db.py
│   └── clear_db.py
│
└── logs/
    └── app.log
```

---

## Development

### Backend Development

The FastAPI backend runs with auto-reload enabled. Any changes to Python files will automatically reload the server.

```bash
uv run uvicorn api.main:app --reload --port 8000
```

### Frontend Development

Vite provides hot module replacement (HMR) for instant updates.

```bash
cd frontend
npm run dev
```

### API Documentation

FastAPI automatically generates interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Troubleshooting

### Backend Issues

**LM Studio not responding**
- Check LM Studio is open and server running on port 1234
- Verify: `curl http://localhost:1234/v1/models`

**ModuleNotFoundError**
```bash
uv pip install -r requirements.txt
```

**Port 8000 already in use**
```bash
# Find and kill process
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Frontend Issues

**Port 3000 already in use**
- Vite will automatically try port 3001, 3002, etc.
- Or manually edit `frontend/vite.config.js` port setting

**Dependencies not installed**
```bash
cd frontend
npm install
```

**API connection failed (CORS errors)**
- Ensure backend is running on port 8000
- Check CORS settings in `api/main.py`

### General Issues

**No documents indexed**
- Upload PDFs via the **Upload PDFs** tab first
- Check status bar for "Vector DB: Ready"

**Slow embeddings**
- First run downloads `all-MiniLM-L6-v2` model (~80MB)
- Cached locally after first use

---

## Features

### ✅ React Frontend
- Modern, responsive UI
- Real-time chat interface
- Drag & drop PDF upload
- Progress indicators
- Source citations
- System status monitoring

### ✅ FastAPI Backend
- RESTful API design
- Automatic API documentation
- File upload handling
- Vector database management
- Chat history support
- Error handling

### ✅ AI Capabilities
- Conversational RAG
- Source attribution
- Multi-document support
- Context-aware responses
- Chat memory

---

## Migration from Streamlit

The legacy Streamlit app is still available in `app/streamlit_app.py`:

```bash
uv run streamlit run app/streamlit_app.py
```

However, the React + FastAPI architecture provides:
- Better separation of concerns
- API reusability
- Modern, faster UI
- Better deployment options
- Mobile-friendly interface

---

## Building for Production

### Frontend Build

```bash
cd frontend
npm run build
```

Outputs to `frontend/dist/` — serve with any static file server.

### Backend Production

```bash
uv run uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Or use Gunicorn:
```bash
uv run gunicorn api.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

---

## License

MIT

---

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review API docs at `/docs`
3. Check browser console for frontend errors
4. Check backend logs for API errors
