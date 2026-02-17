"""FastAPI backend for PDF RAG system."""
import os
import sys
from pathlib import Path
from typing import List

from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.models import (
    QueryRequest, QueryResponse, PDFUploadResponse, 
    StatusResponse, ErrorResponse, ClearDBRequest, ClearDBResponse,
    Source, ChatStats, AgentRequest, AgentResponse, ReasoningStep
)
from src.config import config
from src.pdf_processor import PDFProcessor
from src.embeddings import EmbeddingGenerator
from src.vector_store import VectorStore
from src.llm_handler import LLMHandler
from src.agent_handler import AgentHandler
from src.utils import setup_logger

# Initialize
logger = setup_logger(__name__)

app = FastAPI(
    title="PDF RAG API",
    description="AI-powered question-answering for PDF documents",
    version="1.0.0"
)

# CORS middleware - allow React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
vector_store = None
llm_handler = None
qa_chain = None
conversation_chain = None
agent_handler = None

# Stats tracking
STATS_FILE = Path("data/chat_stats.json")


def load_stats() -> ChatStats:
    """Load chat statistics from file."""
    if STATS_FILE.exists():
        try:
            import json
            from datetime import datetime
            with open(STATS_FILE, 'r') as f:
                data = json.load(f)
                return ChatStats(**data)
        except Exception as e:
            logger.error(f"Failed to load stats: {e}")
    
    # Return default stats with session start time
    from datetime import datetime
    return ChatStats(session_start=datetime.now().isoformat())


def save_stats(stats: ChatStats):
    """Save chat statistics to file."""
    try:
        import json
        STATS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(STATS_FILE, 'w') as f:
            json.dump(stats.model_dump(), f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save stats: {e}")


def update_stats(response_time: float, input_tokens: int = None, output_tokens: int = None):
    """Update chat statistics after a query."""
    from datetime import datetime
    
    stats = load_stats()
    stats.total_queries += 1
    stats.total_response_time += response_time
    stats.avg_response_time = round(stats.total_response_time / stats.total_queries, 2)
    
    if input_tokens is not None and input_tokens > 0:
        stats.total_input_tokens += input_tokens
    if output_tokens is not None and output_tokens > 0:
        stats.total_output_tokens += output_tokens
    
    stats.total_tokens = stats.total_input_tokens + stats.total_output_tokens
    stats.last_query_time = datetime.now().isoformat()
    
    save_stats(stats)
    return stats


def initialize_rag_system():
    """Initialize RAG system components."""
    global vector_store, llm_handler, qa_chain, conversation_chain, agent_handler
    
    try:
        # Initialize vector store
        vector_store = VectorStore()
        
        # Try to load existing vector store
        try:
            vector_store.load_existing()
            logger.info("Vector store loaded successfully")
            
            # Initialize LLM and chains
            llm_handler = LLMHandler()
            retriever = vector_store.as_retriever()
            qa_chain = llm_handler.build_qa_chain(retriever)
            conversation_chain = llm_handler.build_conversation_chain(retriever)
            
            # Initialize agent handler
            agent_handler = AgentHandler(llm_handler.llm, retriever)
            
            logger.info("RAG system initialized successfully (with agent)")
            return True
        except Exception as e:
            logger.warning(f"Vector store not found or empty: {e}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to initialize RAG system: {e}")
        return False


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    logger.info("Starting PDF RAG API...")
    initialize_rag_system()


@app.get("/", response_model=dict)
async def root():
    """Root endpoint."""
    return {
        "message": "PDF RAG API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=dict)
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """Get system status."""
    try:
        # Check vector DB
        vector_db_exists = False
        pdfs_indexed = 0
        total_chunks = 0
        
        if vector_store and vector_store._store:
            vector_db_exists = True
            total_chunks = vector_store._store._collection.count()
        
        # Count PDFs
        pdf_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
        if pdf_dir.exists():
            pdfs_indexed = len(list(pdf_dir.glob("*.pdf")))
        
        # Check LM Studio
        lm_studio_connected = False
        try:
            import requests
            lm_studio_url = config.get("lm_studio.base_url", "http://localhost:1234/v1")
            response = requests.get(f"{lm_studio_url}/models", timeout=2)
            lm_studio_connected = response.status_code == 200
        except:
            pass
        
        return StatusResponse(
            status="ready" if vector_db_exists else "no_data",
            pdfs_indexed=pdfs_indexed,
            total_chunks=total_chunks,
            vector_db_exists=vector_db_exists,
            lm_studio_connected=lm_studio_connected
        )
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload", response_model=PDFUploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """Upload and process a PDF file."""
    global vector_store, llm_handler, qa_chain, conversation_chain
    
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed"
            )
        
        # Save PDF
        pdf_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
        pdf_path = pdf_dir / file.filename
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        
        content = await file.read()
        with open(pdf_path, 'wb') as f:
            f.write(content)
        
        logger.info(f"Saved PDF: {file.filename}")
        
        # Process PDF
        pdf_processor = PDFProcessor()
        chunks = pdf_processor.process_pdf(str(pdf_path))
        
        logger.info(f"Created {len(chunks)} chunks from {file.filename}")
        
        # Get page count
        pages_processed = len(set(chunk.metadata.get('page', 0) for chunk in chunks))
        
        # Create or update vector store
        if vector_store is None:
            vector_store = VectorStore()
        
        # Add documents to vector store
        if vector_store._store is None:
            # Create new store
            vector_store.create_from_documents(chunks)
        else:
            # Add to existing store
            vector_store._store.add_documents(chunks)
        
        logger.info(f"Embedded and stored {len(chunks)} chunks")
        
        # Reinitialize chains and agent
        llm_handler = LLMHandler()
        retriever = vector_store.as_retriever()
        qa_chain = llm_handler.build_qa_chain(retriever)
        conversation_chain = llm_handler.build_conversation_chain(retriever)
        agent_handler = AgentHandler(llm_handler.llm, retriever)
        
        return PDFUploadResponse(
            message="PDF processed successfully",
            filename=file.filename,
            chunks_created=len(chunks),
            pages_processed=pages_processed
        )
        
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Query the RAG system."""
    import time
    
    start_time = time.time()
    
    try:
        if not llm_handler or not conversation_chain or not qa_chain:
            # Try to initialize
            if not initialize_rag_system():
                raise HTTPException(
                    status_code=400,
                    detail="No documents indexed. Please upload PDFs first."
                )
        
        # Query
        if request.use_conversation:
            result = llm_handler.chat(conversation_chain, request.question)
        else:
            result = llm_handler.ask(qa_chain, request.question)
        
        # Calculate response time
        response_time = time.time() - start_time
        
        # Extract token usage if available
        input_tokens = None
        output_tokens = None
        
        # Get token usage from LLM handler result
        if 'token_usage' in result:
            token_usage = result['token_usage']
            input_tokens = token_usage.get('prompt_tokens', 0)
            output_tokens = token_usage.get('completion_tokens', 0)
        
        # Format sources
        sources = []
        for source in result.get('sources', []):
            sources.append(Source(
                page=source.get('page'),
                source=source.get('source'),
                content=source.get('text', '')
            ))
        
        # Update stats
        update_stats(response_time, input_tokens, output_tokens)
        
        return QueryResponse(
            answer=result['answer'],
            sources=sources,
            chat_history=request.chat_history + [
                {"role": "user", "content": request.question},
                {"role": "assistant", "content": result['answer']}
            ],
            response_time=round(response_time, 2),
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )
        
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear", response_model=ClearDBResponse)
async def clear_database(request: ClearDBRequest):
    """Clear vector database and optionally all data."""
    global vector_store, llm_handler, qa_chain, conversation_chain
    
    try:
        cleared_items = []
        
        # Close and clear vector store first
        if vector_store and vector_store._store:
            try:
                # Get the ChromaDB client and close it
                client = vector_store._store._client
                # Delete collection first
                try:
                    client.delete_collection(vector_store.collection_name)
                except:
                    pass
                # Clear the client
                try:
                    client.clear_system_cache()
                except:
                    pass
                vector_store._store = None
            except Exception as e:
                logger.warning(f"Error closing vector store: {e}")
        
        # Reset all instances
        vector_store = None
        llm_handler = None
        qa_chain = None
        conversation_chain = None
        
        # Force garbage collection multiple times
        import gc
        gc.collect()
        gc.collect()
        
        # Wait longer for file handles to be released
        import time
        time.sleep(2)
        
        # Clear vector DB
        vector_db_dir = Path(config.get("vector_store.persist_directory", "vector_db/chroma_db"))
        if vector_db_dir.exists():
            import shutil
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    shutil.rmtree(vector_db_dir, ignore_errors=True)
                    if not vector_db_dir.exists():
                        cleared_items.append("vector_database")
                        logger.info("Cleared vector database")
                        break
                    time.sleep(1)
                except Exception as e:
                    if attempt == max_retries - 1:
                        logger.error(f"Failed to delete vector DB after {max_retries} attempts: {e}")
                        # Try to at least delete the files we can
                        for root, dirs, files in os.walk(vector_db_dir, topdown=False):
                            for name in files:
                                try:
                                    os.remove(os.path.join(root, name))
                                except:
                                    pass
                        raise HTTPException(
                            status_code=500, 
                            detail="Could not fully delete vector database. Some files may be locked. Please restart the server and try again."
                        )
                    time.sleep(1)
        
        if request.clear_all:
            # Clear processed data
            processed_dir = Path(config.get("data.processed_dir", "data/processed"))
            if processed_dir.exists():
                import shutil
                shutil.rmtree(processed_dir)
                processed_dir.mkdir(parents=True, exist_ok=True)
                cleared_items.append("processed_data")
            
            # Clear embeddings cache
            embeddings_dir = Path(config.get("data.embeddings_dir", "data/embeddings"))
            if embeddings_dir.exists():
                import shutil
                shutil.rmtree(embeddings_dir)
                embeddings_dir.mkdir(parents=True, exist_ok=True)
                cleared_items.append("embeddings_cache")
            
            # Clear PDFs
            pdfs_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
            if pdfs_dir.exists():
                for pdf in pdfs_dir.glob("*.pdf"):
                    pdf.unlink()
                cleared_items.append("pdf_files")
            
            # Reset chat stats
            from datetime import datetime
            stats = ChatStats(session_start=datetime.now().isoformat())
            save_stats(stats)
            cleared_items.append("chat_stats")
            
            logger.info("Cleared all data and reset stats")
        
        return ClearDBResponse(
            message="Database cleared successfully",
            cleared_items=cleared_items
        )
        
    except Exception as e:
        logger.error(f"Clear failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/pdfs/{filename}")
async def delete_pdf(filename: str):
    """Delete a specific PDF and its associated vector data."""
    global vector_store, llm_handler, qa_chain, conversation_chain
    
    try:
        pdf_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
        pdf_path = pdf_dir / filename
        
        if not pdf_path.exists():
            raise HTTPException(status_code=404, detail="PDF not found")
        
        # Delete the PDF file
        pdf_path.unlink()
        logger.info(f"Deleted PDF: {filename}")
        
        # Rebuild vector store without this PDF
        # This requires reprocessing all remaining PDFs
        remaining_pdfs = list(pdf_dir.glob("*.pdf"))
        
        if remaining_pdfs:
            # Close current vector store
            if vector_store and vector_store._store:
                try:
                    vector_store._store.delete_collection()
                    vector_store._store = None
                except:
                    pass
            
            vector_store = None
            llm_handler = None
            qa_chain = None
            conversation_chain = None
            
            import gc
            gc.collect()
            
            # Delete vector DB
            vector_db_dir = Path(config.get("vector_store.persist_directory", "vector_db/chroma_db"))
            if vector_db_dir.exists():
                import shutil
                import time
                time.sleep(1)
                shutil.rmtree(vector_db_dir)
            
            # Reprocess remaining PDFs
            pdf_processor = PDFProcessor()
            all_chunks = []
            for pdf in remaining_pdfs:
                chunks = pdf_processor.process_pdf(str(pdf))
                all_chunks.extend(chunks)
            
            # Recreate vector store
            vector_store = VectorStore()
            vector_store.create_from_documents(all_chunks)
            
            # Reinitialize chains and agent
            llm_handler = LLMHandler()
            retriever = vector_store.as_retriever()
            qa_chain = llm_handler.build_qa_chain(retriever)
            conversation_chain = llm_handler.build_conversation_chain(retriever)
            agent_handler = AgentHandler(llm_handler.llm, retriever)
            
            logger.info(f"Rebuilt vector store with {len(all_chunks)} chunks from {len(remaining_pdfs)} PDFs")
        else:
            # No PDFs left, clear everything
            if vector_store and vector_store._store:
                try:
                    vector_store._store.delete_collection()
                except:
                    pass
            
            vector_store = None
            llm_handler = None
            qa_chain = None
            conversation_chain = None
            agent_handler = None
            
            import gc
            gc.collect()
            
            vector_db_dir = Path(config.get("vector_store.persist_directory", "vector_db/chroma_db"))
            if vector_db_dir.exists():
                import shutil
                import time
                time.sleep(1)
                shutil.rmtree(vector_db_dir)
            
            logger.info("All PDFs deleted, vector store cleared")
        
        return {
            "message": f"PDF '{filename}' deleted successfully",
            "remaining_pdfs": len(remaining_pdfs)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete PDF failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/pdfs", response_model=List[dict])
async def list_pdfs():
    """List all uploaded PDFs."""
    try:
        pdf_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
        pdfs = []
        
        if pdf_dir.exists():
            for pdf_file in pdf_dir.glob("*.pdf"):
                pdfs.append({
                    "filename": pdf_file.name,
                    "size": pdf_file.stat().st_size,
                    "modified": pdf_file.stat().st_mtime
                })
        
        return pdfs
    except Exception as e:
        logger.error(f"List PDFs failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats", response_model=ChatStats)
async def get_stats():
    """Get chat statistics."""
    try:
        return load_stats()
    except Exception as e:
        logger.error(f"Get stats failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/stats/reset")
async def reset_stats():
    """Reset chat statistics."""
    try:
        from datetime import datetime
        stats = ChatStats(session_start=datetime.now().isoformat())
        save_stats(stats)
        return {"message": "Stats reset successfully", "stats": stats}
    except Exception as e:
        logger.error(f"Reset stats failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/agent/query", response_model=AgentResponse)
async def agent_query(request: AgentRequest):
    """
    Agent-based query for complex multi-step questions.
    
    The agent can use multiple tools:
    - search_documents: Search PDF content
    - list_pdfs: List available documents
    - calculator: Perform calculations
    - get_pdf_metadata: Get file information
    """
    import time
    
    start_time = time.time()
    
    try:
        global agent_handler
        
        if not agent_handler:
            # Try to initialize
            if not initialize_rag_system():
                raise HTTPException(
                    status_code=400,
                    detail="No documents indexed. Please upload PDFs first."
                )
        
        # Query using agent
        result = agent_handler.query(request.question)
        
        # Calculate response time
        response_time = time.time() - start_time
        
        # Get token usage if available (from agent's internal tracking)
        input_tokens = None
        output_tokens = None
        
        # Note: Agent uses multiple LLM calls, token tracking is complex
        # For now, we'll track at the endpoint level in future enhancements
        
        # Format reasoning steps
        reasoning_steps = [
            ReasoningStep(
                tool=step["tool"],
                input=step["input"],
                output=step["output"]
            )
            for step in result.get("reasoning_steps", [])
        ]
        
        # Update stats
        update_stats(response_time, input_tokens, output_tokens)
        
        return AgentResponse(
            answer=result["answer"],
            reasoning_steps=reasoning_steps,
            tools_used=result.get("tools_used", []),
            response_time=round(response_time, 2),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            error=result.get("error")
        )
        
    except Exception as e:
        logger.error(f"Agent query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
