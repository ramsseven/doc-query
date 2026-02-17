from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from src.embeddings import EmbeddingGenerator
from src.config import config
from src.utils import setup_logger

logger = setup_logger("vector_store")


class VectorStore:
    """
    Manages ChromaDB via LangChain Chroma wrapper.

    LangChain used:
      - Chroma.from_documents() : embeds chunks + stores vectors in one call
      - Chroma()                 : loads existing persisted vector store
      - .as_retriever()          : returns LangChain retriever used in chains
      - .similarity_search()     : direct semantic search with scores

    LangChain handles:
      - Calling the embedding model on each chunk automatically
      - Storing vectors + metadata + raw text in ChromaDB
      - Embedding queries at search time
    """

    def __init__(self,
                 persist_directory: str | None = None,
                 collection_name: str | None = None,
                 embedding_model_name: str | None = None):

        self.persist_directory  = persist_directory  or config.get("vector_store.persist_directory", "./vector_db/chroma_db")
        self.collection_name    = collection_name    or config.get("vector_store.collection_name", "pdf_documents")
        self.embedding_model    = embedding_model_name or config.get("embeddings.model_name", "all-MiniLM-L6-v2")

        # LangChain embedding wrapper (all-MiniLM-L6-v2)
        self.embedder = EmbeddingGenerator(model_name=self.embedding_model)
        self.embeddings = self.embedder.get_langchain_embeddings()

        self._store: Chroma | None = None
        logger.info(f"VectorStore configured | db={self.persist_directory} | collection={self.collection_name}")

    def create_from_documents(self, chunks: list[Document]) -> Chroma:
        """
        Create a NEW vector store from LangChain Document chunks.

        Internally LangChain:
          1. Calls embedding model on each chunk's page_content
          2. Stores vectors + metadata + text in ChromaDB
          3. Persists to disk automatically

        Use this in setup_db.py (first time / re-index).
        """
        logger.info(f"Creating vector store from {len(chunks)} chunks...")

        self._store = Chroma.from_documents(
            documents=chunks,
            embedding=self.embeddings,
            persist_directory=self.persist_directory,
            collection_name=self.collection_name
        )

        logger.info(f"[OK] Vector store created | {len(chunks)} chunks stored")
        return self._store

    def load_existing(self) -> Chroma:
        """
        Load an already-persisted vector store from disk.
        Use this in the app (after setup_db.py has been run).
        """
        logger.info(f"Loading existing vector store from {self.persist_directory}")

        self._store = Chroma(
            persist_directory=self.persist_directory,
            embedding_function=self.embeddings,
            collection_name=self.collection_name
        )

        count = self._store._collection.count()
        logger.info(f"[OK] Vector store loaded | {count} chunks available")
        return self._store

    def as_retriever(self, k: int | None = None) -> VectorStoreRetriever:
        """
        Return a LangChain VectorStoreRetriever.
        Plug this directly into RetrievalQA or ConversationalRetrievalChain.

        At query time LangChain will:
          1. Embed the user question using all-MiniLM-L6-v2
          2. Search ChromaDB for top-k similar chunks
          3. Return chunks as context to the LLM chain
        """
        if self._store is None:
            raise RuntimeError("Vector store not initialised. Call load_existing() or create_from_documents() first.")

        top_k = k or config.get("retrieval.top_k", 5)
        return self._store.as_retriever(search_kwargs={"k": top_k})

    def similarity_search(self, query: str, k: int = 5) -> list[Document]:
        """
        Direct similarity search — returns top-k matching Document chunks.
        Useful for testing retrieval quality outside of a chain.
        """
        if self._store is None:
            raise RuntimeError("Vector store not initialised.")
        return self._store.similarity_search(query, k=k)

    def clear(self):
        """Delete the collection from ChromaDB"""
        if self._store is not None:
            self._store.delete_collection()
            self._store = None
            logger.info(f"[OK] Collection '{self.collection_name}' deleted")
        else:
            logger.warning("No active store to clear")
