from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from pathlib import Path
from src.utils import setup_logger, validate_pdf_path

logger = setup_logger("pdf_processor")


class PDFProcessor:
    """
    Loads and chunks PDF files using LangChain components.

    LangChain used:
      - PyMuPDFLoader     : loads PDF pages as LangChain Documents
                            auto-attaches metadata (page number, source)
      - RecursiveCharacterTextSplitter : splits documents into chunks
                            preserves metadata on every chunk
    """

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size    = chunk_size
        self.chunk_overlap = chunk_overlap

        # LangChain text splitter
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len
        )
        logger.info(
            f"PDFProcessor ready | "
            f"chunk_size={chunk_size} | chunk_overlap={chunk_overlap}"
        )

    def load_pdf(self, pdf_path: str) -> list[Document]:
        """
        Load a PDF and return one LangChain Document per page.
        Each Document has:
          .page_content  → raw text of the page
          .metadata      → {"source": "path/to/file.pdf", "page": 0, ...}
        """
        if not validate_pdf_path(pdf_path):
            raise ValueError(f"Invalid PDF: {pdf_path}")

        logger.info(f"Loading PDF: {pdf_path}")

        # LangChain PyMuPDFLoader — handles extraction internally
        loader = PyMuPDFLoader(pdf_path)
        documents = loader.load()

        logger.info(f"Loaded {len(documents)} pages from {Path(pdf_path).name}")
        return documents

    def split_documents(self, documents: list[Document]) -> list[Document]:
        """
        Split LangChain Documents into smaller chunks.
        Metadata (page number, source) is automatically carried
        into every chunk by LangChain.
        """
        logger.info(f"Splitting {len(documents)} pages into chunks...")

        chunks = self.splitter.split_documents(documents)

        logger.info(f"Created {len(chunks)} chunks")
        return chunks

    def process_pdf(self, pdf_path: str) -> list[Document]:
        """
        Full pipeline: load PDF → split into chunks.
        Returns list of LangChain Document objects ready
        to be embedded and stored in ChromaDB.

        Each chunk has:
          .page_content  → chunk text
          .metadata      → {"source": "...", "page": N, ...}
        """
        documents = self.load_pdf(pdf_path)
        chunks    = self.split_documents(documents)

        logger.info(
            f"process_pdf complete | "
            f"{Path(pdf_path).name} → {len(chunks)} chunks"
        )
        return chunks

    def process_multiple_pdfs(self, pdf_paths: list[str]) -> list[Document]:
        """Process multiple PDFs and combine all chunks"""
        all_chunks = []
        for pdf_path in pdf_paths:
            try:
                chunks = self.process_pdf(pdf_path)
                all_chunks.extend(chunks)
            except Exception as e:
                logger.error(f"Failed to process {pdf_path}: {e}")
        logger.info(f"Total chunks from {len(pdf_paths)} PDFs: {len(all_chunks)}")
        return all_chunks
