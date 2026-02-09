"""Intelligent file renaming using LLM."""

import asyncio
import logging
import re
from typing import List, Optional

import ollama

from file_sorter.config import config
from file_sorter.models import FileMetadata

logger = logging.getLogger(__name__)


class IntelligentRenamer:
    """Generates descriptive filenames using LLM."""

    def __init__(
        self,
        model: Optional[str] = None,
        host: Optional[str] = None,
    ):
        """Initialize renamer.

        Args:
            model: Ollama model name (default from config)
            host: Ollama host URL (default from config)
        """
        self.model = model or config.OLLAMA_MODEL
        self.host = host or config.OLLAMA_HOST
        self.client = ollama.Client(host=self.host)
        self._semaphore = asyncio.Semaphore(config.CONCURRENT_REQUESTS)

    async def rename_batch(
        self, files: List[FileMetadata]
    ) -> List[FileMetadata]:
        """Generate names for multiple files concurrently.

        Args:
            files: List of file metadata

        Returns:
            Updated list with suggested names
        """
        tasks = [self._rename_single(file_meta) for file_meta in files]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Rename error for {files[i].path}: {result}")
                files[i].error = str(result)
            else:
                files[i] = result

        return files

    async def _rename_single(self, file_meta: FileMetadata) -> FileMetadata:
        """Generate name for a single file.

        Args:
            file_meta: File metadata

        Returns:
            Updated file metadata with suggested name
        """
        async with self._semaphore:
            # Skip if no content
            if not file_meta.is_processable:
                file_meta.suggested_name = file_meta.original_name
                return file_meta

            try:
                suggested_name = await self._generate_name(file_meta)
                file_meta.suggested_name = suggested_name
            except Exception as e:
                logger.error(f"Rename failed for {file_meta.path}: {e}")
                file_meta.error = str(e)
                file_meta.suggested_name = file_meta.original_name

            return file_meta

    async def _generate_name(self, file_meta: FileMetadata) -> str:
        """Generate descriptive filename.

        Args:
            file_meta: File metadata

        Returns:
            Suggested filename (without extension)
        """
        prompt = self._build_rename_prompt(file_meta)

        # Run in executor
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.client.generate(
                model=self.model,
                prompt=prompt,
            ),
        )

        # Parse and sanitize response
        suggested_name = self._parse_rename_response(response["response"])

        # Add extension
        return suggested_name + file_meta.extension

    def _build_rename_prompt(self, file_meta: FileMetadata) -> str:
        """Build rename prompt.

        Args:
            file_meta: File metadata

        Returns:
            Formatted prompt
        """
        prompt = f"""Generate a descriptive filename for this file based on its content.

Original name: {file_meta.original_name}
Category: {file_meta.category or "Unknown"}

Content Preview:
{file_meta.content[:800] if file_meta.content else "No content"}

Rules:
- Use lowercase with underscores (snake_case)
- Maximum 50 characters
- Be specific and descriptive
- NO file extension (we'll add it automatically)
- Focus on the main topic or purpose of the file

Examples:
- "2024_tax_return_w2_form"
- "beach_sunset_vacation_photo"
- "quarterly_sales_report_q3"
- "family_reunion_group_photo"

Generate ONLY the filename, nothing else:
"""
        return prompt

    def _parse_rename_response(self, response: str) -> str:
        """Parse and sanitize LLM response.

        Args:
            response: Raw LLM response

        Returns:
            Sanitized filename (without extension)
        """
        # Extract the suggested name (usually first line or quoted text)
        lines = [line.strip() for line in response.split("\n") if line.strip()]
        if not lines:
            return "unnamed_file"

        suggested = lines[0]

        # Remove quotes if present
        suggested = suggested.strip('"\'')

        # Remove any file extensions that may have been added
        suggested = re.sub(r"\.[a-z0-9]+$", "", suggested, flags=re.IGNORECASE)

        # Convert to lowercase and replace spaces/special chars with underscores
        suggested = suggested.lower()
        suggested = re.sub(r"[^\w\s-]", "", suggested)  # Remove special chars
        suggested = re.sub(r"[-\s]+", "_", suggested)  # Replace spaces/hyphens

        # Limit length
        if len(suggested) > 50:
            suggested = suggested[:50]

        # Remove trailing underscores
        suggested = suggested.strip("_")

        # Ensure not empty
        if not suggested:
            return "unnamed_file"

        return suggested


# Global renamer instance
renamer = IntelligentRenamer()
