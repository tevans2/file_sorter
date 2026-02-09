"""File scanner for discovering files to process."""

from pathlib import Path
from typing import List

from file_sorter.config import config
from file_sorter.models import FileMetadata


class FileScanner:
    """Scans directories to find processable files."""

    def __init__(self, root_path: str | Path):
        """Initialize scanner with root directory.

        Args:
            root_path: Root directory to scan
        """
        self.root_path = Path(root_path).resolve()
        if not self.root_path.exists():
            raise ValueError(f"Path does not exist: {self.root_path}")
        if not self.root_path.is_dir():
            raise ValueError(f"Path is not a directory: {self.root_path}")

    def find_files(self, recursive: bool = True) -> List[FileMetadata]:
        """Find all processable files in the directory.

        Args:
            recursive: Whether to scan subdirectories

        Returns:
            List of FileMetadata objects for discovered files
        """
        files = []

        if recursive:
            pattern = "**/*"
        else:
            pattern = "*"

        for path in self.root_path.glob(pattern):
            # Skip directories
            if not path.is_file():
                continue

            # Skip ignored patterns
            if config.should_ignore(path):
                continue

            # Skip unsupported file types
            if not config.is_supported_file(path):
                continue

            # Skip files that are too large
            try:
                size_mb = path.stat().st_size / (1024 * 1024)
                if size_mb > config.MAX_FILE_SIZE_MB:
                    continue
            except OSError:
                continue

            # Create metadata
            metadata = FileMetadata(
                path=path,
                original_name=path.name,
                extension=path.suffix.lower(),
            )
            files.append(metadata)

        return files

    def __repr__(self) -> str:
        """String representation."""
        return f"FileScanner(root={self.root_path})"
