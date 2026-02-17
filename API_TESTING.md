# API Testing Examples

Test the FastAPI backend endpoints using curl or any HTTP client.

## Prerequisites
- Backend running on http://localhost:8000
- LM Studio server running on http://localhost:1234

---

## Health & Status

### Health Check
```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy"
}
```

### System Status
```bash
curl http://localhost:8000/status
```

**Response:**
```json
{
  "status": "ready",
  "pdfs_indexed": 2,
  "total_chunks": 842,
  "vector_db_exists": true,
  "lm_studio_connected": true
}
```

---

## PDF Management

### Upload PDF

**Windows PowerShell:**
```powershell
curl -X POST http://localhost:8000/upload `
  -F "file=@C:\path\to\document.pdf"
```

**Linux/Mac:**
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@/path/to/document.pdf"
```

**Response:**
```json
{
  "message": "PDF processed successfully",
  "filename": "document.pdf",
  "chunks_created": 842,
  "pages_processed": 350
}
```

### List PDFs
```bash
curl http://localhost:8000/pdfs
```

**Response:**
```json
[
  {
    "filename": "document1.pdf",
    "size": 2458624,
    "modified": 1707840000.0
  },
  {
    "filename": "document2.pdf",
    "size": 1234567,
    "modified": 1707843600.0
  }
]
```

---

## Querying

### Simple Query
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is this document about?",
    "chat_history": [],
    "use_conversation": false
  }'
```

### Conversational Query with History
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Tell me more about that topic",
    "chat_history": [
      {
        "role": "user",
        "content": "What is machine learning?"
      },
      {
        "role": "assistant",
        "content": "Machine learning is a subset of AI..."
      }
    ],
    "use_conversation": true
  }'
```

**Response:**
```json
{
  "answer": "The document discusses artificial intelligence and machine learning techniques...",
  "sources": [
    {
      "page": 5,
      "source": "document.pdf",
      "content": "Machine learning is a method of data analysis that automates analytical model building..."
    },
    {
      "page": 12,
      "source": "document.pdf",
      "content": "Deep learning is a subset of machine learning that uses neural networks..."
    }
  ],
  "chat_history": [
    {
      "role": "user",
      "content": "What is this document about?"
    },
    {
      "role": "assistant",
      "content": "The document discusses artificial intelligence..."
    }
  ]
}
```

---

## Database Management

### Clear Vector Database Only
```bash
curl -X POST http://localhost:8000/clear \
  -H "Content-Type: application/json" \
  -d '{
    "clear_all": false
  }'
```

**Response:**
```json
{
  "message": "Database cleared successfully",
  "cleared_items": ["vector_database"]
}
```

### Clear Everything (PDFs + Database)
```bash
curl -X POST http://localhost:8000/clear \
  -H "Content-Type: application/json" \
  -d '{
    "clear_all": true
  }'
```

**Response:**
```json
{
  "message": "Database cleared successfully",
  "cleared_items": [
    "vector_database",
    "processed_data",
    "embeddings_cache",
    "pdf_files"
  ]
}
```

---

## Python Examples

### Using requests library

```python
import requests

BASE_URL = "http://localhost:8000"

# Upload PDF
def upload_pdf(file_path):
    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(f"{BASE_URL}/upload", files=files)
    return response.json()

# Query documents
def query_documents(question, chat_history=None):
    payload = {
        "question": question,
        "chat_history": chat_history or [],
        "use_conversation": True
    }
    response = requests.post(f"{BASE_URL}/query", json=payload)
    return response.json()

# Get status
def get_status():
    response = requests.get(f"{BASE_URL}/status")
    return response.json()

# Example usage
if __name__ == "__main__":
    # Check status
    status = get_status()
    print(f"Status: {status}")
    
    # Upload PDF
    result = upload_pdf("path/to/document.pdf")
    print(f"Upload result: {result}")
    
    # Query
    result = query_documents("What is the main topic?")
    print(f"Answer: {result['answer']}")
    print(f"Sources: {len(result['sources'])}")
```

---

## JavaScript/Fetch Examples

```javascript
const BASE_URL = 'http://localhost:8000';

// Upload PDF
async function uploadPDF(file) {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch(`${BASE_URL}/upload`, {
    method: 'POST',
    body: formData
  });
  
  return await response.json();
}

// Query documents
async function queryDocuments(question, chatHistory = []) {
  const response = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      question,
      chat_history: chatHistory,
      use_conversation: true
    })
  });
  
  return await response.json();
}

// Get status
async function getStatus() {
  const response = await fetch(`${BASE_URL}/status`);
  return await response.json();
}

// Example usage
(async () => {
  // Check status
  const status = await getStatus();
  console.log('Status:', status);
  
  // Query
  const result = await queryDocuments('What is this about?');
  console.log('Answer:', result.answer);
  console.log('Sources:', result.sources.length);
})();
```

---

## Testing Workflow

### 1. Check System Status
```bash
curl http://localhost:8000/status
```
Verify:
- `vector_db_exists: true`
- `lm_studio_connected: true`

### 2. Upload Test Document
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@test.pdf"
```

### 3. Query the Document
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Summarize this document",
    "use_conversation": true
  }'
```

### 4. Follow-up Question
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the key points?",
    "chat_history": [
      {"role": "user", "content": "Summarize this document"},
      {"role": "assistant", "content": "Previous response..."}
    ],
    "use_conversation": true
  }'
```

### 5. Clear and Reset
```bash
curl -X POST http://localhost:8000/clear \
  -H "Content-Type: application/json" \
  -d '{"clear_all": true}'
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Only PDF files are allowed"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Failed to process PDF: [error details]"
}
```

### No Documents Indexed
```json
{
  "detail": "No documents indexed. Please upload PDFs first."
}
```

---

## Performance Testing

### Upload Performance
```bash
time curl -X POST http://localhost:8000/upload \
  -F "file=@large_document.pdf"
```

### Query Performance
```bash
time curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Test question"}'
```

---

## API Documentation

Visit the interactive API documentation at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

These provide:
- Complete API schema
- Interactive testing
- Request/response examples
- Model definitions
