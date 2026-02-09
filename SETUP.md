# Setup Guide

Quick guide to get File Sorter up and running.

## Prerequisites Checklist

- [ ] Python 3.9 or higher installed
- [ ] Ollama installed (from ollama.ai)
- [ ] Tesseract OCR installed (optional, for image text extraction)

## Step-by-Step Setup

### 1. Install Dependencies

```bash
# Navigate to project directory
cd /Users/tate/Developer/projects/file_sorter

# Install the package
pip install -e .
```

### 2. Install Ollama and Models

```bash
# If you haven't installed Ollama yet:
# Visit https://ollama.ai and download the installer

# Start Ollama (if not already running)
ollama serve

# In a new terminal, download required models
ollama pull llama3.3      # Main text model
ollama pull llava         # Vision model for images
```

### 3. Verify Installation

```bash
# Check if command is available
file-sorter --help

# You should see the help text with available commands
```

### 4. Optional: Configure Settings

```bash
# Copy example env file
cp .env.example .env

# Edit settings (optional)
nano .env
```

### 5. Test with Sample Files

```bash
# Create a test directory
mkdir -p ~/test_files
cd ~/test_files

# Add some test files (PDFs, images, text files)
# ...

# Run a dry-run to see what would happen
file-sorter organize ~/test_files

# Review the output
# If satisfied, run with --execute to actually organize
file-sorter organize ~/test_files --execute
```

## Verification

### Check Ollama is Running

```bash
# Test Ollama connection
curl http://localhost:11434/api/tags

# Should return JSON with available models
```

### Check Dependencies

```bash
# Verify Python packages
pip list | grep -E "ollama|click|rich|pymupdf|chardet|pillow"
```

### Run Tests

```bash
# Install test dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/
```

## Common Issues

### Ollama Not Found

If you get "Connection refused" errors:
1. Make sure Ollama is running: `ollama serve`
2. Check the default port (11434) is not in use
3. Verify `OLLAMA_HOST` in `.env` if you changed the default

### Tesseract Not Found

If you get Tesseract errors when processing images:
```bash
# macOS
brew install tesseract

# Linux
sudo apt-get install tesseract-ocr
```

### Import Errors

If you get module import errors:
```bash
# Reinstall in editable mode
pip install -e .

# Or install all dependencies explicitly
pip install ollama pymupdf4llm python-docx pytesseract chardet pillow click rich python-dotenv
```

## Next Steps

1. Read the [README.md](README.md) for detailed usage instructions
2. Try organizing a small folder first (dry-run)
3. Review the categories and adjust if needed
4. Process your actual files with `--execute`

## Quick Reference

```bash
# Organize files (dry-run)
file-sorter organize /path/to/folder

# Organize files (execute)
file-sorter organize /path/to/folder --execute

# Rename only (no categorization)
file-sorter rename /path/to/folder --execute

# Use different model
file-sorter organize /path/to/folder --model mistral

# Debug mode
file-sorter --debug organize /path/to/folder
```
