"""Basic tests for core functionality."""

import pytest
from pathlib import Path
from file_sorter.models import FileMetadata
from file_sorter.config import config


def test_file_metadata_creation():
    """Test FileMetadata creation."""
    # Create a temporary test file
    test_file = Path(__file__)

    metadata = FileMetadata(
        path=test_file,
        original_name=test_file.name,
        extension=test_file.suffix,
    )

    assert metadata.path == test_file
    assert metadata.original_name == test_file.name
    assert metadata.extension == test_file.suffix
    assert metadata.size_bytes > 0
    assert metadata.size_mb > 0


def test_file_metadata_is_processable():
    """Test is_processable property."""
    test_file = Path(__file__)

    # Without content
    metadata = FileMetadata(
        path=test_file,
        original_name=test_file.name,
        extension=test_file.suffix,
    )
    assert not metadata.is_processable

    # With content
    metadata.content = "some content"
    assert metadata.is_processable

    # With error
    metadata.error = "some error"
    assert not metadata.is_processable


def test_config_supported_extensions():
    """Test supported file extensions."""
    assert ".pdf" in config.SUPPORTED_EXTENSIONS
    assert ".txt" in config.SUPPORTED_EXTENSIONS
    assert ".jpg" in config.SUPPORTED_EXTENSIONS
    assert ".docx" in config.SUPPORTED_EXTENSIONS


def test_config_is_supported_file():
    """Test is_supported_file method."""
    assert config.is_supported_file(Path("test.pdf"))
    assert config.is_supported_file(Path("test.txt"))
    assert config.is_supported_file(Path("test.jpg"))
    assert not config.is_supported_file(Path("test.xyz"))


def test_config_should_ignore():
    """Test should_ignore method."""
    assert config.should_ignore(Path(".hidden"))
    assert config.should_ignore(Path("__pycache__"))
    assert config.should_ignore(Path(".git"))
    assert not config.should_ignore(Path("normal_file.txt"))
