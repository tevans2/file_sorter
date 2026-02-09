"""LLM-based file classification using Ollama."""

import asyncio
import logging
import re
from typing import List, Optional, Tuple

import ollama

from file_sorter.config import config
from file_sorter.models import FileMetadata

logger = logging.getLogger(__name__)


class LLMClassifier:
    """Classifies files using local LLM via Ollama."""

    def __init__(
        self,
        model: Optional[str] = None,
        vision_model: Optional[str] = None,
        host: Optional[str] = None,
    ):
        """Initialize classifier.

        Args:
            model: Ollama model name (default from config)
            vision_model: Ollama vision model name (default from config)
            host: Ollama host URL (default from config)
        """
        self.model = model or config.OLLAMA_MODEL
        self.vision_model = vision_model or config.OLLAMA_VISION_MODEL
        self.host = host or config.OLLAMA_HOST
        self.client = ollama.Client(host=self.host)
        self._semaphore = asyncio.Semaphore(config.CONCURRENT_REQUESTS)

    async def classify_batch(
        self, files: List[FileMetadata]
    ) -> List[FileMetadata]:
        """Classify multiple files concurrently.

        Args:
            files: List of file metadata to classify

        Returns:
            Updated list with classifications
        """
        tasks = [self._classify_single(file_meta) for file_meta in files]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Classification error for {files[i].path}: {result}")
                files[i].error = str(result)
            else:
                files[i] = result

        return files

    async def _classify_single(self, file_meta: FileMetadata) -> FileMetadata:
        """Classify a single file.

        Args:
            file_meta: File metadata

        Returns:
            Updated file metadata with category and confidence
        """
        async with self._semaphore:
            # Skip if no content
            if not file_meta.is_processable:
                file_meta.category = "Other"
                file_meta.confidence = 0.0
                return file_meta

            # Use vision model for images
            is_image = file_meta.extension in [
                ".jpg",
                ".jpeg",
                ".png",
                ".gif",
                ".bmp",
                ".tiff",
                ".webp",
            ]

            try:
                # Use vision model for images only if enabled
                if is_image and config.ENABLE_VISION_MODEL:
                    category, confidence = await self._classify_image(file_meta)
                else:
                    category, confidence = await self._classify_text(file_meta)

                file_meta.category = category
                file_meta.confidence = confidence

            except Exception as e:
                logger.error(f"Classification failed for {file_meta.path}: {e}")
                file_meta.error = str(e)
                file_meta.category = "Other"
                file_meta.confidence = 0.0

            return file_meta

    async def _classify_text(
        self, file_meta: FileMetadata
    ) -> Tuple[str, float]:
        """Classify text-based file.

        Args:
            file_meta: File metadata

        Returns:
            Tuple of (category, confidence)
        """
        prompt = self._build_classification_prompt(file_meta)

        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.client.generate(
                model=self.model,
                prompt=prompt,
            ),
        )

        return self._parse_classification_response(response["response"])

    async def _classify_image(
        self, file_meta: FileMetadata
    ) -> Tuple[str, float]:
        """Classify image file using vision model.

        Args:
            file_meta: File metadata

        Returns:
            Tuple of (category, confidence)
        """
        prompt = f"""Analyze this image and categorize it.

Image: {file_meta.original_name}
OCR Text: {file_meta.content[:500] if file_meta.content else "No text detected"}

Categories:
- Photos - Events (birthdays, weddings, parties, celebrations)
- Photos - Travel (vacation, trips, landmarks, sightseeing)
- Photos - Family (portraits, candid family photos, people)
- Work Documents (screenshots, diagrams, charts)
- Technical (screenshots, code, diagrams)
- Other

Respond with:
CATEGORY: [category name]
CONFIDENCE: [0-100]
"""

        try:
            # Read image for vision model
            with open(file_meta.path, "rb") as f:
                image_data = f.read()

            # Run in executor
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.generate(
                    model=self.vision_model,
                    prompt=prompt,
                    images=[image_data],
                ),
            )

            return self._parse_classification_response(response["response"])
        except Exception as e:
            logger.error(f"Vision model error: {e}")
            # Fallback to OCR-based classification
            return await self._classify_text(file_meta)

    def _build_classification_prompt(self, file_meta: FileMetadata) -> str:
        """Build classification prompt.

        Args:
            file_meta: File metadata

        Returns:
            Formatted prompt
        """
        categories_str = "\n".join(f"- {cat}" for cat in config.CATEGORIES)

        prompt = f"""You are a file organization expert. Analyze this file and categorize it.

File: {file_meta.original_name}
Content Preview:
{file_meta.content[:1000] if file_meta.content else "No content"}

Categories:
{categories_str}

Choose the most appropriate category based on the content and context.

Respond with exactly this format:
CATEGORY: [category name from the list above]
CONFIDENCE: [number from 0-100 indicating how confident you are]

Example:
CATEGORY: Work Documents
CONFIDENCE: 85
"""
        return prompt

    def _parse_classification_response(
        self, response: str
    ) -> Tuple[str, float]:
        """Parse LLM response to extract category and confidence.

        Args:
            response: Raw LLM response

        Returns:
            Tuple of (category, confidence)
        """
        # Default values
        category = "Other"
        confidence = 0.0

        # Extract category
        category_match = re.search(
            r"CATEGORY:\s*(.+?)(?:\n|$)", response, re.IGNORECASE
        )
        if category_match:
            category = category_match.group(1).strip()
            # Validate against known categories
            if category not in config.CATEGORIES:
                # Try fuzzy match
                category_lower = category.lower()
                for valid_cat in config.CATEGORIES:
                    if category_lower in valid_cat.lower() or valid_cat.lower() in category_lower:
                        category = valid_cat
                        break
                else:
                    category = "Other"

        # Extract confidence
        confidence_match = re.search(
            r"CONFIDENCE:\s*(\d+)", response, re.IGNORECASE
        )
        if confidence_match:
            confidence = float(confidence_match.group(1)) / 100.0
            confidence = max(0.0, min(1.0, confidence))  # Clamp to [0, 1]

        return category, confidence


# Global classifier instance
classifier = LLMClassifier()
