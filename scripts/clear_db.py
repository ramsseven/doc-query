#!/usr/bin/env python3
"""
clear_db.py — reset the vector database and optionally processed files.

Usage:
    uv run python scripts/clear_db.py               # clear vector DB only
    uv run python scripts/clear_db.py --all         # clear everything
    uv run python scripts/clear_db.py --embeddings  # clear embedding cache only
    uv run python scripts/clear_db.py --chunks      # clear processed chunk files
    uv run python scripts/clear_db.py --yes         # skip confirmation prompt
"""

import sys
import shutil
import argparse
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.vector_store import VectorStore
from src.config import config
from src.utils import setup_logger

logger = setup_logger("clear_db")


def clear_vector_db(persist_directory: str, collection_name: str):
    """Clear ChromaDB via LangChain then wipe the directory"""
    print("🗑️  Clearing vector database...")

    try:
        vs = VectorStore(
            persist_directory=persist_directory,
            collection_name=collection_name
        )
        vs.load_existing()
        vs.clear()
        logger.info("LangChain Chroma collection deleted")
    except Exception as e:
        logger.warning(f"Could not clear via LangChain client: {e}")

    # Also wipe the persist directory files
    db_path = Path(persist_directory)
    if db_path.exists():
        shutil.rmtree(db_path)
        db_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Removed and recreated: {persist_directory}")

    print("[OK] Vector database cleared")


def clear_embeddings():
    """Clear HuggingFace model cache (optional — usually you want to keep this)"""
    print("🗑️  Clearing embeddings cache...")
    embeddings_dir = Path("data/embeddings")
    cleared = 0
    if embeddings_dir.exists():
        for f in embeddings_dir.glob("*"):
            f.unlink()
            cleared += 1
    print(f"[OK] Cleared {cleared} embedding cache file(s)")


def clear_processed_chunks():
    """Clear LangChain-processed chunk JSON files"""
    print("🗑️  Clearing processed chunk files...")
    processed_dir = Path("data/processed")
    cleared = 0
    if processed_dir.exists():
        for f in processed_dir.glob("*.json"):
            f.unlink()
            cleared += 1
    print(f"[OK] Cleared {cleared} chunk file(s)")


def clear_logs():
    print("🗑️  Clearing logs...")
    logs_dir = Path("logs")
    cleared = 0
    if logs_dir.exists():
        for f in logs_dir.glob("*.log"):
            f.unlink()
            cleared += 1
    print(f"[OK] Cleared {cleared} log file(s)")


def confirm(message: str) -> bool:
    response = input(f"\n⚠️  {message} (yes/no): ").strip().lower()
    return response in ["yes", "y"]


def main():
    parser = argparse.ArgumentParser(
        description="Clear PDF RAG system database and processed files"
    )
    parser.add_argument("--all",        action="store_true", help="Clear everything")
    parser.add_argument("--embeddings", action="store_true", help="Clear embedding cache")
    parser.add_argument("--chunks",     action="store_true", help="Clear processed chunks")
    parser.add_argument("--logs",       action="store_true", help="Clear log files")
    parser.add_argument("--yes",        action="store_true", help="Skip confirmation")
    args = parser.parse_args()

    persist_dir     = config.get("vector_store.persist_directory", "./vector_db/chroma_db")
    collection_name = config.get("vector_store.collection_name", "pdf_documents")

    print("\n🧹 PDF RAG System — Clear Utility")
    print("=" * 40)

    if args.all:
        if args.yes or confirm("Delete ALL data: vector DB, chunks, embeddings, logs?"):
            clear_vector_db(persist_dir, collection_name)
            clear_embeddings()
            clear_processed_chunks()
            clear_logs()
            print("\n[OK] All data cleared.")
            print("▶️  Run setup_db.py to re-initialise.\n")
        else:
            print("[ERROR] Cancelled.")

    elif args.embeddings:
        if args.yes or confirm("Clear embedding cache files?"):
            clear_embeddings()

    elif args.chunks:
        if args.yes or confirm("Clear processed chunk JSON files?"):
            clear_processed_chunks()

    elif args.logs:
        if args.yes or confirm("Clear log files?"):
            clear_logs()

    else:
        # Default — clear vector DB only
        if args.yes or confirm("Clear the ChromaDB vector database?"):
            clear_vector_db(persist_dir, collection_name)
            print("\n[OK] Vector database cleared.")
            print("▶️  Run setup_db.py to re-populate.\n")
        else:
            print("[ERROR] Cancelled.")


if __name__ == "__main__":
    main()
