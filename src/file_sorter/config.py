"""Configuration for file sorter."""

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""

    # Ollama settings
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.3")
    OLLAMA_VISION_MODEL: str = os.getenv("OLLAMA_VISION_MODEL", "llava:latest")
    ENABLE_VISION_MODEL: bool = os.getenv("ENABLE_VISION_MODEL", "true").lower() in ["true", "1", "yes"]

    # Processing limits
    MAX_CONTENT_CHARS: int = int(os.getenv("MAX_CONTENT_CHARS", "5000"))
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "100"))
    CONCURRENT_REQUESTS: int = int(os.getenv("CONCURRENT_REQUESTS", "3"))

    # File patterns to ignore
    IGNORE_PATTERNS: List[str] = os.getenv(
        "IGNORE_PATTERNS", ".*,__pycache__,.git,node_modules"
    ).split(",")

    # Supported file extensions
    SUPPORTED_EXTENSIONS = {
        # Documents
        ".pdf",
        ".txt",
        ".md",
        ".docx",
        ".doc",
        # Images
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".bmp",
        ".tiff",
        ".webp",
    }

    # Categories for classification
    CATEGORIES = [
        "Work Documents",
        "Personal Documents",
        "Financial",
        "Photos - Events",
        "Photos - Travel",
        "Photos - Family",
        "Technical",
        "Other",
    ]

    @classmethod
    def is_supported_file(cls, path: Path) -> bool:
        """Check if file extension is supported."""
        return path.suffix.lower() in cls.SUPPORTED_EXTENSIONS

    @classmethod
    def should_ignore(cls, path: Path) -> bool:
        """Check if file/folder should be ignored."""
        name = path.name
        return any(
            name.startswith(pattern.strip())
            or name == pattern.strip()
            for pattern in cls.IGNORE_PATTERNS
        )


# Global config instance
config = Config()
