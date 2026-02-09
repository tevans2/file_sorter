"""Data models for file sorter."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class FileMetadata:
    """Represents a file being processed."""

    path: Path
    original_name: str
    extension: str
    content: Optional[str] = None
    size_bytes: int = 0
    category: Optional[str] = None
    suggested_name: Optional[str] = None
    confidence: float = 0.0
    error: Optional[str] = None

    def __post_init__(self):
        """Initialize computed fields."""
        if not self.original_name:
            self.original_name = self.path.name
        if not self.extension:
            self.extension = self.path.suffix.lower()
        if not self.size_bytes and self.path.exists():
            self.size_bytes = self.path.stat().st_size

    @property
    def is_processable(self) -> bool:
        """Check if file can be processed."""
        return self.content is not None and not self.error

    @property
    def size_mb(self) -> float:
        """Get file size in MB."""
        return self.size_bytes / (1024 * 1024)

    def __str__(self) -> str:
        """String representation."""
        return f"FileMetadata(name={self.original_name}, category={self.category}, confidence={self.confidence:.2f})"
