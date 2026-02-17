"""Pydantic models for API request/response validation."""
from typing import List, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Request model for querying the RAG system."""
    question: str = Field(..., min_length=1, description="User's question")
    chat_history: Optional[List[dict]] = Field(default=[], description="Previous chat messages")
    use_conversation: bool = Field(default=True, description="Use conversational chain with memory")


class Source(BaseModel):
    """Source document metadata."""
    page: Optional[int] = None
    source: Optional[str] = None
    content: str


class QueryResponse(BaseModel):
    """Response model for query results."""
    answer: str
    sources: List[Source] = []
    chat_history: List[dict] = []
    response_time: Optional[float] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None


class PDFUploadResponse(BaseModel):
    """Response model for PDF upload."""
    message: str
    filename: str
    chunks_created: int
    pages_processed: int


class StatusResponse(BaseModel):
    """Response model for system status."""
    status: str
    pdfs_indexed: int
    total_chunks: int
    vector_db_exists: bool
    lm_studio_connected: bool


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: Optional[str] = None


class ClearDBRequest(BaseModel):
    """Request model for clearing database."""
    clear_all: bool = Field(default=False, description="Clear all data including PDFs")


class ClearDBResponse(BaseModel):
    """Response model for clear database."""
    message: str
    cleared_items: List[str] = []


class ChatStats(BaseModel):
    """Chat statistics model."""
    total_queries: int = 0
    total_response_time: float = 0.0
    avg_response_time: float = 0.0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    session_start: Optional[str] = None
    last_query_time: Optional[str] = None


class AgentRequest(BaseModel):
    """Request model for agent-based queries."""
    question: str = Field(..., min_length=1, description="User's question")


class ReasoningStep(BaseModel):
    """Individual reasoning step from agent."""
    tool: str
    input: str
    output: str


class AgentResponse(BaseModel):
    """Response model for agent queries."""
    answer: str
    reasoning_steps: List[ReasoningStep] = []
    tools_used: List[str] = []
    response_time: Optional[float] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    error: Optional[str] = None
