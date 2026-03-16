import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    ANTHROPIC_API_KEY: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 100

    MAX_RESULTS: int = 5
    MAX_HISTORY: int = 4

    CHROMA_PATH: str = "./chroma_db"

    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: tuple = (".pdf", ".ppt", ".pptx", ".doc", ".docx")

    SUMMARY_MAX_WORDS: int = 300
    SUMMARY_MAX_TOKENS: int = 500


config = Config()
