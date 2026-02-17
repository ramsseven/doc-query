import os
import json
import logging
import time
import hashlib
import re
from pathlib import Path
from typing import Any
from datetime import datetime


# ============================================================
# LOGGING
# ============================================================

def setup_logger(name: str, log_file: str = "logs/app.log",
                 level=logging.INFO) -> logging.Logger:
    """Setup logger with file and console handlers"""
    Path("logs").mkdir(exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # File handler
    fh = logging.FileHandler(log_file)
    fh.setLevel(level)
    fh.setFormatter(formatter)

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(level)
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)

    return logger


logger = setup_logger("pdf_rag")


# ============================================================
# DIRECTORY MANAGEMENT
# ============================================================

def ensure_directories():
    """Create all required project directories"""
    dirs = [
        "data/pdfs",
        "data/processed",
        "data/embeddings",
        "vector_db/chroma_db",
        "logs"
    ]
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
    logger.info("All required directories verified/created")


# ============================================================
# FILE UTILITIES
# ============================================================

def save_json(data: Any, filepath: str, indent: int = 2):
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    logger.info(f"Saved JSON → {filepath}")


def load_json(filepath: str) -> Any:
    if not Path(filepath).exists():
        raise FileNotFoundError(f"File not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def get_pdf_files(directory: str = "data/pdfs") -> list[Path]:
    pdf_dir = Path(directory)
    if not pdf_dir.exists():
        logger.warning(f"PDF directory not found: {directory}")
        return []
    pdfs = list(pdf_dir.glob("*.pdf"))
    logger.info(f"Found {len(pdfs)} PDF(s) in {directory}")
    return pdfs


def get_file_hash(filepath: str) -> str:
    """MD5 hash of a file — used to detect duplicate PDFs"""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            h.update(chunk)
    return h.hexdigest()


def get_file_size(filepath: str, unit: str = "mb") -> float:
    size_bytes = Path(filepath).stat().st_size
    units = {"bytes": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3}
    return round(size_bytes / units.get(unit.lower(), 1), 2)


# ============================================================
# TEXT UTILITIES
# ============================================================

def clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\t+", " ", text)
    return text.strip()


def count_tokens_approx(text: str) -> int:
    """Rough estimate: 1 token ≈ 4 characters"""
    return len(text) // 4


# ============================================================
# VALIDATION
# ============================================================

def validate_pdf_path(pdf_path: str) -> bool:
    path = Path(pdf_path)
    if not path.exists():
        logger.error(f"PDF not found: {pdf_path}")
        return False
    if path.suffix.lower() != ".pdf":
        logger.error(f"Not a PDF file: {pdf_path}")
        return False
    if path.stat().st_size == 0:
        logger.error(f"PDF is empty: {pdf_path}")
        return False
    logger.info(f"Validated PDF: {pdf_path} ({get_file_size(pdf_path)} MB)")
    return True


def validate_chunks(chunks: list) -> bool:
    """Validate LangChain Document objects have page_content"""
    if not chunks:
        logger.error("No chunks provided")
        return False
    for i, chunk in enumerate(chunks):
        if not hasattr(chunk, "page_content") or not chunk.page_content.strip():
            logger.error(f"Chunk {i} missing page_content")
            return False
    logger.info(f"Validated {len(chunks)} chunks")
    return True


# ============================================================
# STATS
# ============================================================

def get_chunks_stats(chunks: list) -> dict:
    """Stats for LangChain Document chunks"""
    if not chunks:
        return {}

    lengths = [len(c.page_content) for c in chunks]
    pages   = [c.metadata.get("page", 0) for c in chunks]

    stats = {
        "total_chunks"      : len(chunks),
        "total_pages"       : max(pages) + 1 if pages else 0,
        "avg_chunk_length"  : round(sum(lengths) / len(lengths)),
        "min_chunk_length"  : min(lengths),
        "max_chunk_length"  : max(lengths),
        "total_characters"  : sum(lengths),
        "approx_tokens"     : count_tokens_approx(" ".join(c.page_content for c in chunks)),
        "generated_at"      : datetime.now().isoformat()
    }
    logger.info(f"Stats: {stats['total_chunks']} chunks | "
                f"{stats['total_pages']} pages | "
                f"~{stats['approx_tokens']} tokens")
    return stats


def print_summary(stats: dict):
    print("\n" + "=" * 50)
    print("📊  PROCESSING SUMMARY")
    print("=" * 50)
    for key, value in stats.items():
        print(f"  {key.replace('_', ' ').title():<25}: {value}")
    print("=" * 50 + "\n")


# ============================================================
# TIMER
# ============================================================

class Timer:
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.elapsed = 0.0

    def __enter__(self):
        self.start = time.time()
        return self

    def __exit__(self, *args):
        self.elapsed = round(time.time() - self.start, 3)
        logger.info(f"{self.name} completed in {self.elapsed}s")

    def __str__(self):
        return f"{self.name}: {self.elapsed}s"
