#!/usr/bin/env python3
"""
setup_db.py — initialise the vector database.

Loads PDFs → splits into chunks (LangChain) →
embeds with all-MiniLM-L6-v2 (LangChain) →
stores in ChromaDB (LangChain).

Run once before starting the app.

Usage:
    uv run python scripts/setup_db.py                          # all PDFs in data/pdfs/
    uv run python scripts/setup_db.py --pdf data/pdfs/doc.pdf # specific PDF
    uv run python scripts/setup_db.py --force                  # re-index even if DB exists
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

sys.path.append(str(Path(__file__).parent.parent))

from src.pdf_processor import PDFProcessor
from src.vector_store import VectorStore
from src.config import config
from src.utils import (
    setup_logger, ensure_directories, validate_pdf_path,
    validate_chunks, get_chunks_stats, print_summary,
    save_json, get_pdf_files, get_file_hash, Timer
)

logger = setup_logger("setup_db")


def setup_database(pdf_path: str | None = None, force: bool = False):
    print("\n[INFO] Starting PDF RAG System Setup...")

    # Step 1: Ensure all directories exist
    ensure_directories()

    # Step 2: Find PDFs to process
    if pdf_path:
        pdf_files = [Path(pdf_path)]
    else:
        pdf_files = get_pdf_files("data/pdfs")

    if not pdf_files:
        print("[ERROR] No PDF files found. Add PDFs to data/pdfs/ and re-run.")
        sys.exit(1)

    print(f"\n📄 Found {len(pdf_files)} PDF(s):")
    for f in pdf_files:
        print(f"   - {f.name}")

    # Step 3: Check if DB already exists
    db_meta_path = "data/processed/db_metadata.json"
    if Path(db_meta_path).exists() and not force:
        print("\n⚠️  Database already exists.")
        print("    Use --force to re-process and overwrite.")
        print("    Or run: uv run python scripts/clear_db.py")
        sys.exit(0)

    # Step 4: Initialise LangChain components
    print("\n⚙️  Initialising LangChain components...")

    processor = PDFProcessor(
        chunk_size=config.get("pdf_processing.chunk_size", 1000),
        chunk_overlap=config.get("pdf_processing.chunk_overlap", 200)
    )

    vector_store = VectorStore(
        persist_directory=config.get("vector_store.persist_directory"),
        collection_name=config.get("vector_store.collection_name"),
        embedding_model_name=config.get("embeddings.model_name")
    )

    # Step 5: Process PDFs
    all_chunks = []
    db_metadata = {
        "processed_files" : [],
        "total_chunks"    : 0,
        "setup_timestamp" : "",
        "embedding_model" : config.get("embeddings.model_name"),
        "langchain"       : True
    }

    for pdf_file in pdf_files:
        print(f"\n📖 Processing: {pdf_file.name}")

        if not validate_pdf_path(str(pdf_file)):
            print(f"⚠️  Skipping invalid PDF: {pdf_file.name}")
            continue

        with Timer(f"Processing {pdf_file.name}"):
            # LangChain: load PDF + split into chunks
            chunks = processor.process_pdf(str(pdf_file))

        if not validate_chunks(chunks):
            print(f"⚠️  No valid chunks from: {pdf_file.name}")
            continue

        stats = get_chunks_stats(chunks)
        print_summary(stats)

        db_metadata["processed_files"].append({
            "filename"    : pdf_file.name,
            "file_hash"   : get_file_hash(str(pdf_file)),
            "total_chunks": stats["total_chunks"],
            "total_pages" : stats["total_pages"]
        })

        all_chunks.extend(chunks)

    if not all_chunks:
        print("[ERROR] No valid chunks generated. Check your PDF files.")
        sys.exit(1)

    # Step 6: Embed + store in ChromaDB via LangChain
    print(f"\n💾 Embedding {len(all_chunks)} chunks and storing in ChromaDB...")
    print("   (LangChain calls all-MiniLM-L6-v2 automatically)")

    with Timer("Embedding + vector DB storage"):
        # LangChain: embeds each chunk + stores in ChromaDB in one call
        vector_store.create_from_documents(all_chunks)

    # Step 7: Save metadata
    db_metadata["total_chunks"]    = len(all_chunks)
    db_metadata["setup_timestamp"] = datetime.now().isoformat()
    save_json(db_metadata, db_meta_path)

    print("\n" + "=" * 50)
    print("[OK]  SETUP COMPLETE!")
    print("=" * 50)
    print(f"   PDFs processed  : {len(db_metadata['processed_files'])}")
    print(f"   Total chunks    : {len(all_chunks)}")
    print(f"   Embedding model : {config.get('embeddings.model_name')}")
    print(f"   Vector DB       : {config.get('vector_store.persist_directory')}")
    print("=" * 50)
    print("\n▶️  Start LM Studio server, then run:")
    print("   uv run streamlit run app/streamlit_app.py\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Setup ChromaDB vector store for PDF RAG system"
    )
    parser.add_argument(
        "--pdf", type=str, default=None,
        help="Path to a specific PDF (default: all PDFs in data/pdfs/)"
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Force re-processing even if DB already exists"
    )
    args = parser.parse_args()
    setup_database(pdf_path=args.pdf, force=args.force)
