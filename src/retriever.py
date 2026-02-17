from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from src.vector_store import VectorStore
from src.utils import setup_logger

logger = setup_logger("retriever")


class Retriever:
    """
    Wraps LangChain VectorStoreRetriever for semantic search.

    LangChain used:
      - VectorStoreRetriever : at query time, LangChain automatically
                               embeds the query using all-MiniLM-L6-v2
                               then searches ChromaDB for top-k chunks.
                               No manual .encode() or search calls needed.

    This class is used:
      1. Directly — for testing retrieval results
      2. Inside chains (llm_handler.py) — as retriever= argument
    """

    def __init__(self, vector_store: VectorStore, k: int = 5):
        self.vector_store = vector_store
        self.k = k
        logger.info(f"Retriever ready | top_k={k}")

    def get_langchain_retriever(self) -> VectorStoreRetriever:
        """
        Return raw LangChain retriever.
        Pass this to RetrievalQA or ConversationalRetrievalChain.
        """
        return self.vector_store.as_retriever(k=self.k)

    def retrieve(self, query: str) -> list[Document]:
        """
        Run a semantic search and return top-k Document chunks.

        LangChain handles:
          1. Embedding the query with all-MiniLM-L6-v2
          2. Searching ChromaDB
          3. Returning matching Document objects with metadata

        Each returned Document has:
          .page_content → chunk text
          .metadata     → {"source": "file.pdf", "page": N, ...}
        """
        logger.info(f"Retrieving top {self.k} chunks for query: '{query[:60]}...'")
        results = self.vector_store.similarity_search(query, k=self.k)
        logger.info(f"Retrieved {len(results)} chunks")
        return results

    def retrieve_with_sources(self, query: str) -> list[dict]:
        """
        Retrieve chunks and format with source info for display in UI.
        Returns list of dicts with text, page, and source filename.
        """
        docs = self.retrieve(query)
        formatted = []
        for doc in docs:
            formatted.append({
                "text"    : doc.page_content,
                "page"    : doc.metadata.get("page", "N/A"),
                "source"  : doc.metadata.get("source", "Unknown"),
            })
        return formatted
