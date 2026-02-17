from langchain_huggingface import HuggingFaceEmbeddings
from src.utils import setup_logger

logger = setup_logger("embeddings")


class EmbeddingGenerator:
    """
    Wraps all-MiniLM-L6-v2 via LangChain HuggingFaceEmbeddings.

    LangChain used:
      - HuggingFaceEmbeddings : LangChain-compatible wrapper around
                                SentenceTransformer models.
                                Plugs directly into LangChain vector
                                stores — no manual .encode() calls needed.

    Model runs locally inside the Python process.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2",
                 device: str = "cpu"):

        logger.info(f"Loading embedding model: {model_name} on {device}")

        # LangChain HuggingFaceEmbeddings wrapper
        self.embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={"device": device},
            encode_kwargs={"normalize_embeddings": True}
        )

        self.model_name = model_name
        logger.info(f"[OK] Embedding model ready: {model_name}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a list of text strings.
        Used internally by LangChain vector stores.
        Returns list of float vectors.
        """
        return self.embeddings.embed_documents(texts)

    def embed_query(self, query: str) -> list[float]:
        """
        Embed a single query string.
        Used internally by LangChain retriever at query time.
        Returns a single float vector.
        """
        return self.embeddings.embed_query(query)

    def get_langchain_embeddings(self) -> HuggingFaceEmbeddings:
        """
        Return the raw LangChain embeddings object.
        Pass this directly into Chroma.from_documents() or
        Chroma() constructor.
        """
        return self.embeddings
