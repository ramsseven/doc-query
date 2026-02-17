# Quick Start Guide - PDF RAG System (React + FastAPI)

## Prerequisites Check
- [ ] Python 3.11+ installed
- [ ] Node.js 18+ installed
- [ ] UV package manager installed
- [ ] LM Studio downloaded and model loaded

---

## 5-Minute Setup

### 1. Install Dependencies (One-time)

**Backend**
```powershell
# In project root
uv pip install -r requirements.txt
```

**Frontend**
```powershell
cd frontend
npm install
cd ..
```

### 2. Start LM Studio
1. Open LM Studio application
2. Go to **Local Server** tab (⟷ icon)
3. Select your model (e.g., Mistral 7B Instruct)
4. Click **Start Server**
5. Wait for "Server running on port 1234" message

### 3. Start Backend API

Open **Terminal 1**:
```powershell
start_backend.bat
```

Or manually:
```powershell
uv run uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Wait for**: `Uvicorn running on http://0.0.0.0:8000`

### 4. Start Frontend

Open **Terminal 2**:
```powershell
start_frontend.bat
```

Or manually:
```powershell
cd frontend
npm run dev
```

**Wait for**: `Local: http://localhost:3000/`

### 5. Open Browser

Navigate to: **http://localhost:3000**

---

## First Time Usage

### Step 1: Upload a PDF
1. Click **📤 Upload PDFs** tab
2. Drag & drop a PDF file (or click to browse)
3. Click **Upload & Process**
4. Wait for processing to complete (you'll see chunks created)

### Step 2: Ask Questions
1. Click **💬 Chat** tab
2. Type a question about your document
3. Press Enter or click send (➤)
4. View AI response with source citations

### Step 3: View Sources
1. Click "📚 X sources" under any AI response
2. See relevant excerpts from your PDF
3. Check page numbers and source file

---

## Daily Usage

### Starting the System
1. **LM Studio** → Start Server (if not running)
2. **Terminal 1** → `start_backend.bat`
3. **Terminal 2** → `start_frontend.bat`
4. **Browser** → http://localhost:3000

### Stopping the System
1. Frontend: Press `Ctrl+C` in Terminal 2
2. Backend: Press `Ctrl+C` in Terminal 1
3. LM Studio: Click **Stop Server** (optional)

---

## Verification Checklist

### ✅ Status Bar Indicators

After starting, check the status bar at the top of the UI:

- 🟢 **LM Studio: Connected** — LM Studio server is running
- 🟢 **Vector DB: Ready** — PDFs have been indexed
- 📊 **X chunks** — Number of document chunks indexed
- 📁 **X PDFs** — Number of PDF files uploaded

### ⚠️ Common Status Issues

| Indicator | Status | Action |
|-----------|--------|--------|
| LM Studio | 🔴 Disconnected | Start LM Studio server |
| Vector DB | 🟡 Empty | Upload PDFs first |
| Vector DB | 🔴 Error | Check backend logs |

---

## Quick Tests

### Test 1: Backend API
```powershell
curl http://localhost:8000/health
```
**Expected**: `{"status":"healthy"}`

### Test 2: LM Studio
```powershell
curl http://localhost:1234/v1/models
```
**Expected**: JSON with model info

### Test 3: Full System
1. Upload a PDF via UI
2. Ask: "What is this document about?"
3. Get response with sources

---

## Troubleshooting

### Backend won't start
**Error**: `Address already in use`
```powershell
# Kill existing process on port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Frontend won't start
**Error**: `Cannot find module`
```powershell
cd frontend
rm -rf node_modules
npm install
```

### No response from AI
**Check**:
1. LM Studio server is running (green status)
2. PDFs are uploaded (Vector DB: Ready)
3. Backend logs for errors

### Slow responses
**Normal behavior**:
- First query: 5-15 seconds (model loading)
- Subsequent queries: 2-5 seconds
- Large documents: May take longer

---

## Useful Commands

### Backend
```powershell
# Start backend
uv run uvicorn api.main:app --reload --port 8000

# View API docs
start http://localhost:8000/docs

# Check status
curl http://localhost:8000/status
```

### Frontend
```powershell
# Start frontend
cd frontend
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Database
```powershell
# Clear vector database only
uv run python scripts/clear_db.py

# Clear everything (PDFs + DB)
uv run python scripts/clear_db.py --all --yes

# Rebuild database
uv run python scripts/setup_db.py
```

---

## File Locations

| Data | Location |
|------|----------|
| Uploaded PDFs | `data/pdfs/` |
| Vector DB | `vector_db/chroma_db/` |
| Logs | `logs/app.log` |
| Frontend build | `frontend/dist/` |

---

## Next Steps

### Add More Documents
- Upload PDFs one at a time via UI
- Each PDF is automatically processed and indexed
- No restart needed

### Advanced Queries
- Ask follow-up questions (conversation memory)
- Request summaries or specific sections
- Compare information across documents

### Customize
- Edit `config.yaml` for chunk sizes
- Modify prompts in `src/llm_handler.py`
- Customize UI in `frontend/src/`

---

## Support

**API Documentation**: http://localhost:8000/docs

**Logs**: Check `logs/app.log` for backend errors

**Browser Console**: Press F12 for frontend errors

**LM Studio**: Check LM Studio logs tab for model issues
