"""Content extraction from various file types."""

import logging
from pathlib import Path
from typing import Optional

import chardet
from PIL import Image

from file_sorter.config import config
from file_sorter.models import FileMetadata

logger = logging.getLogger(__name__)


class ContentExtractor:
    """Extracts text content from different file types."""

    def extract(self, file_meta: FileMetadata) -> FileMetadata:
        """Extract content from a file.

        Args:
            file_meta: File metadata object

        Returns:
            Updated FileMetadata with content or error
        """
        path = file_meta.path
        ext = file_meta.extension

        try:
            # Dispatch to appropriate extractor
            if ext == ".pdf":
                content = self._extract_pdf(path)
            elif ext in [".docx", ".doc"]:
                content = self._extract_docx(path)
            elif ext in [".txt", ".md"]:
                content = self._extract_text(path)
            elif ext in [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"]:
                content = self._extract_image(path)
            else:
                file_meta.error = f"Unsupported file type: {ext}"
                return file_meta

            # Truncate content if too long
            if content and len(content) > config.MAX_CONTENT_CHARS:
                content = content[: config.MAX_CONTENT_CHARS] + "\n...[truncated]"

            file_meta.content = content

        except Exception as e:
            logger.error(f"Error extracting content from {path}: {e}")
            file_meta.error = str(e)

        return file_meta

    def _extract_pdf(self, path: Path) -> Optional[str]:
        """Extract text from PDF using pymupdf4llm.

        Args:
            path: Path to PDF file

        Returns:
            Extracted text content in markdown format
        """
        try:
            import pymupdf4llm

            # Extract as markdown for better structure
            md_text = pymupdf4llm.to_markdown(str(path))
            return md_text
        except ImportError:
            logger.error("pymupdf4llm not installed")
            return None
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return None

    def _extract_docx(self, path: Path) -> Optional[str]:
        """Extract text from DOCX file.

        Args:
            path: Path to DOCX file

        Returns:
            Extracted text content
        """
        try:
            from docx import Document

            doc = Document(str(path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(paragraphs)
        except ImportError:
            logger.error("python-docx not installed")
            return None
        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            return None

    def _extract_text(self, path: Path) -> Optional[str]:
        """Extract text from plain text files.

        Args:
            path: Path to text file

        Returns:
            File contents
        """
        try:
            # Detect encoding
            with open(path, "rb") as f:
                raw_data = f.read()
                result = chardet.detect(raw_data)
                encoding = result["encoding"] or "utf-8"

            # Read with detected encoding
            with open(path, "r", encoding=encoding) as f:
                return f.read()
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            return None

    def _extract_image(self, path: Path) -> Optional[str]:
        """Extract text from image using OCR.

        Args:
            path: Path to image file

        Returns:
            OCR extracted text
        """
        try:
            import pytesseract

            # Open image
            image = Image.open(path)

            # Perform OCR
            text = pytesseract.image_to_string(image)

            # If OCR yields nothing, return basic metadata
            if not text.strip():
                return f"Image: {path.name} ({image.format}, {image.size[0]}x{image.size[1]})"

            return text.strip()
        except ImportError:
            logger.error("pytesseract not installed")
            # Return basic image info
            try:
                image = Image.open(path)
                return f"Image: {path.name} ({image.format}, {image.size[0]}x{image.size[1]})"
            except Exception:
                return f"Image: {path.name}"
        except Exception as e:
            logger.error(f"Image extraction failed: {e}")
            # Return basic info as fallback
            return f"Image: {path.name}"


# Global extractor instance
extractor = ContentExtractor()
