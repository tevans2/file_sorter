"""File organization and moving logic."""

import logging
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

from file_sorter.models import FileMetadata

logger = logging.getLogger(__name__)


class FileOrganizer:
    """Organizes files by moving them to category folders."""

    def __init__(self, target_dir: Path, dry_run: bool = True):
        """Initialize organizer.

        Args:
            target_dir: Base directory for organized files
            dry_run: If True, only preview actions without executing
        """
        self.target_dir = Path(target_dir)
        self.dry_run = dry_run

    def organize(
        self, files: List[FileMetadata]
    ) -> Tuple[List[Tuple[Path, Path]], Dict[str, int]]:
        """Organize files into category folders.

        Args:
            files: List of file metadata with categories and suggested names

        Returns:
            Tuple of (list of (source, dest) moves, category counts)
        """
        moves: List[Tuple[Path, Path]] = []
        category_counts: Dict[str, int] = {}

        for file_meta in files:
            # Skip files with errors
            if file_meta.error:
                logger.warning(f"Skipping {file_meta.path} due to error: {file_meta.error}")
                continue

            # Skip files without category
            if not file_meta.category:
                logger.warning(f"Skipping {file_meta.path} - no category assigned")
                continue

            # Determine destination
            category_folder = self.target_dir / self._sanitize_folder_name(
                file_meta.category
            )

            # Use suggested name if available, otherwise original
            if file_meta.suggested_name:
                dest_name = file_meta.suggested_name
            else:
                dest_name = file_meta.original_name

            dest_path = category_folder / dest_name

            # Handle filename conflicts
            dest_path = self._resolve_conflict(dest_path)

            moves.append((file_meta.path, dest_path))

            # Update counts
            category_counts[file_meta.category] = (
                category_counts.get(file_meta.category, 0) + 1
            )

        # Execute moves if not dry run
        if not self.dry_run:
            self._execute_moves(moves)

        return moves, category_counts

    def _sanitize_folder_name(self, category: str) -> str:
        """Sanitize category name for use as folder name.

        Args:
            category: Category name

        Returns:
            Sanitized folder name
        """
        # Replace special characters with underscores
        sanitized = category.replace(" - ", "_").replace(" ", "_")
        return sanitized

    def _resolve_conflict(self, path: Path) -> Path:
        """Resolve filename conflicts by appending numbers.

        Args:
            path: Proposed destination path

        Returns:
            Path that doesn't conflict with existing files
        """
        if not path.exists():
            return path

        # Extract stem and suffix
        stem = path.stem
        suffix = path.suffix
        parent = path.parent

        # Try appending numbers
        counter = 1
        while True:
            new_path = parent / f"{stem}_{counter}{suffix}"
            if not new_path.exists():
                return new_path
            counter += 1
            if counter > 1000:  # Safety limit
                raise ValueError(f"Too many conflicts for {path}")

    def _execute_moves(self, moves: List[Tuple[Path, Path]]) -> None:
        """Execute file moves.

        Args:
            moves: List of (source, destination) tuples
        """
        for source, dest in moves:
            try:
                # Create parent directory if needed
                dest.parent.mkdir(parents=True, exist_ok=True)

                # Move file
                shutil.move(str(source), str(dest))
                logger.info(f"Moved: {source} -> {dest}")

            except Exception as e:
                logger.error(f"Failed to move {source} to {dest}: {e}")

    def rename_only(
        self, files: List[FileMetadata]
    ) -> Tuple[List[Tuple[Path, Path]], int]:
        """Rename files in place without reorganizing.

        Args:
            files: List of file metadata with suggested names

        Returns:
            Tuple of (list of (source, dest) renames, count of renamed files)
        """
        renames: List[Tuple[Path, Path]] = []

        for file_meta in files:
            # Skip files with errors or no suggested name
            if file_meta.error or not file_meta.suggested_name:
                continue

            # Skip if name hasn't changed
            if file_meta.suggested_name == file_meta.original_name:
                continue

            # Determine destination (same directory, new name)
            dest_path = file_meta.path.parent / file_meta.suggested_name

            # Handle conflicts
            dest_path = self._resolve_conflict(dest_path)

            renames.append((file_meta.path, dest_path))

        # Execute renames if not dry run
        if not self.dry_run:
            self._execute_moves(renames)

        return renames, len(renames)
