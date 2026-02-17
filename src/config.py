import os
import yaml
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()


class Config:
    def __init__(self, config_path: str = "config.yaml"):
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_file, "r") as f:
            self._config = yaml.safe_load(f)

        # LM Studio settings (from .env or config.yaml)
        self.lm_studio_base_url = os.getenv(
            "LM_STUDIO_BASE_URL",
            self.get("llm.base_url", "http://localhost:1234/v1")
        )
        self.lm_studio_api_key = os.getenv(
            "LM_STUDIO_API_KEY",
            self.get("llm.api_key", "lm-studio")
        )
        self.lm_studio_model = os.getenv(
            "LM_STUDIO_MODEL",
            self.get("llm.model", "local-model")
        )

        # Paths
        self.data_dir         = Path("data")
        self.pdf_dir          = self.data_dir / "pdfs"
        self.processed_dir    = self.data_dir / "processed"
        self.embeddings_dir   = self.data_dir / "embeddings"
        self.vector_db_dir    = Path(self.get("vector_store.persist_directory", "./vector_db/chroma_db"))

    def get(self, key_path: str, default=None):
        """Get nested config value using dot notation e.g. 'llm.temperature'"""
        keys = key_path.split(".")
        value = self._config
        for key in keys:
            if not isinstance(value, dict):
                return default
            value = value.get(key, default)
            if value is None:
                return default
        return value


# Singleton instance used across the project
config = Config()
