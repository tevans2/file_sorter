# File Sorter

Intelligent file organization using local LLM (Ollama). Automatically categorizes and renames files based on their content using AI.

## Features

- **Smart Categorization**: Uses LLM to understand file contents and group semantically
- **Intelligent Renaming**: Generates descriptive filenames based on content analysis
- **Multiple File Types**: Supports documents (PDF, DOCX, TXT) and images (JPG, PNG, etc.)
- **Local & Private**: Runs entirely on your machine using Ollama
- **Safe Dry-Run**: Preview all changes before executing
- **Vision Support**: Analyzes images using vision models (llava)

## Installation

### Prerequisites

1. **Python 3.9+**
2. **Ollama**: Install from [ollama.ai](https://ollama.ai)
3. **Tesseract OCR** (for image text extraction):
   ```bash
   # macOS
   brew install tesseract

   # Ubuntu/Debian
   sudo apt-get install tesseract-ocr

   # Windows
   # Download from: https://github.com/UB-Mannheim/tesseract/wiki
   ```

### Install File Sorter

```bash
# Clone or navigate to the project directory
cd file_sorter

# Install in development mode
pip install -e .

# Or install with dev dependencies
pip install -e ".[dev]"
```

### Download Ollama Models

```bash
# Download the default text model (required)
ollama pull llama3.3

# Download the vision model for image analysis (optional but recommended)
# Skip this if you plan to use --no-vision flag or set ENABLE_VISION_MODEL=false
ollama pull llava
```

## Quick Start

### 1. Organize Files

```bash
# Dry-run (preview only) - recommended first step
file-sorter organize /path/to/folder

# Actually move and rename files
file-sorter organize /path/to/folder --execute

# Specify custom output directory
file-sorter organize /path/to/folder --execute --output /path/to/organized
```

### 2. Rename Files Only

```bash
# Dry-run (preview)
file-sorter rename /path/to/folder

# Execute rename
file-sorter rename /path/to/folder --execute
```

## Usage Examples

### Organize Documents

```bash
# Organize your Downloads folder
file-sorter organize ~/Downloads --execute

# Preview organization without moving files
file-sorter organize ~/Desktop
```

### Custom Model

```bash
# Use a different Ollama model
file-sorter organize ~/Documents --model mistral
```

### Non-Recursive Scan

```bash
# Only process files in the target directory (no subdirectories)
file-sorter organize ~/folder --no-recursive
```

### Text-Only Mode (No Vision Model)

```bash
# Process images using only OCR, without vision model (faster, no llava required)
file-sorter organize ~/photos --no-vision --execute

# Useful if you haven't downloaded llava or want faster processing
file-sorter rename ~/images --no-vision --execute
```

## Configuration

Create a `.env` file in your project root to customize settings:

```bash
# Copy the example
cp .env.example .env

# Edit with your preferred settings
nano .env
```

### Available Settings

```bash
# Ollama Configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.3
OLLAMA_VISION_MODEL=llava:latest
ENABLE_VISION_MODEL=true    # Set to false to use only OCR for images (faster, no vision model needed)

# Processing Limits
MAX_CONTENT_CHARS=5000      # Max characters to extract from files
MAX_FILE_SIZE_MB=100        # Skip files larger than this
CONCURRENT_REQUESTS=3       # Concurrent LLM requests

# File Patterns to Ignore
IGNORE_PATTERNS=.*,__pycache__,.git,node_modules
```

## Image Processing Modes

The file sorter offers two modes for processing images:

### Vision Model Mode (Default)
- Uses Ollama's vision model (llava) to visually analyze images
- Provides better categorization based on image content
- Requires downloading llava model (~4GB)
- Slower but more accurate for images
- **Best for**: Photo collections, screenshots, diagrams

### Text-Only Mode
- Uses OCR (Tesseract) to extract text from images
- Falls back to basic image metadata if no text found
- No vision model required (smaller installation)
- Faster processing
- **Best for**: Document scans, receipts, text-heavy images, or when you don't have llava installed

**Enable text-only mode:**
- CLI flag: `--no-vision`
- Environment: `ENABLE_VISION_MODEL=false` in `.env`

## Categories

The classifier organizes files into these categories:

- **Work Documents**: Reports, proposals, business documents
- **Personal Documents**: Letters, receipts, forms
- **Financial**: Invoices, tax documents, banking
- **Photos - Events**: Birthdays, weddings, parties
- **Photos - Travel**: Vacation, trips, landmarks
- **Photos - Family**: Portraits, family photos
- **Technical**: Code, configs, diagrams
- **Other**: Uncategorized files

## Architecture

The application follows a 4-stage pipeline:

```
1. SCAN → 2. EXTRACT → 3. CLASSIFY & RENAME → 4. ORGANIZE
```

### Stage 1: Scanner
Discovers all supported files in the directory, filtering out system files and large files.

### Stage 2: Extractor
Extracts text content using specialized libraries:
- **PDF**: pymupdf4llm (markdown format)
- **DOCX**: python-docx
- **TXT/MD**: Standard reading with encoding detection
- **Images**: OCR via pytesseract + vision model analysis

### Stage 3: Classifier & Renamer
Uses Ollama LLM to:
- Analyze file content and determine category
- Generate descriptive filename
- Provide confidence score

### Stage 4: Organizer
Creates category folders and moves/renames files with conflict resolution.

## CLI Reference

### Global Options

```bash
--debug    Enable debug logging
```

### `organize` Command

Organize files by content and topic.

```bash
file-sorter organize FOLDER [OPTIONS]
```

**Options:**
- `--execute`: Actually move files (default is dry-run)
- `--model TEXT`: Ollama model to use
- `--output PATH`: Output directory for organized files
- `--recursive/--no-recursive`: Scan subdirectories (default: recursive)
- `--no-vision`: Disable vision model for images (use OCR only - faster, no llava needed)

### `rename` Command

Rename files based on content without reorganization.

```bash
file-sorter rename FOLDER [OPTIONS]
```

**Options:**
- `--execute`: Actually rename files (default is dry-run)
- `--model TEXT`: Ollama model to use
- `--recursive/--no-recursive`: Scan subdirectories (default: recursive)
- `--no-vision`: Disable vision model for images (use OCR only - faster, no llava needed)

## Development

### Project Structure

```
file_sorter/
├── src/
│   └── file_sorter/
│       ├── __init__.py
│       ├── models.py           # Data models
│       ├── config.py           # Configuration
│       ├── cli.py              # CLI interface
│       └── core/
│           ├── scanner.py      # File discovery
│           ├── extractor.py    # Content extraction
│           ├── classifier.py   # LLM classification
│           ├── renamer.py      # Intelligent renaming
│           └── organizer.py    # File organization
├── tests/
├── pyproject.toml
└── README.md
```

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest
```

## Troubleshooting

### Ollama Connection Error

**Error**: `Connection refused` or `Cannot connect to Ollama`

**Solution**:
1. Ensure Ollama is running: `ollama serve`
2. Check if models are downloaded: `ollama list`
3. Verify OLLAMA_HOST in `.env` matches your setup

### Tesseract Not Found

**Error**: `TesseractNotFoundError`

**Solution**:
1. Install Tesseract (see Installation section)
2. On Windows, add Tesseract to PATH or set `TESSERACT_CMD` environment variable

### Files Not Categorized

**Issue**: All files end up in "Other" category

**Solution**:
1. Check if Ollama is running and responsive
2. Try a different model: `--model mistral`
3. Ensure files have extractable content (not empty or corrupted)

### Slow Processing

**Issue**: Processing takes too long

**Solution**:
1. Reduce `CONCURRENT_REQUESTS` in `.env` (less memory but slower)
2. Increase `CONCURRENT_REQUESTS` for faster processing (more memory)
3. Use a faster model if available
4. Process smaller batches of files

### Permission Errors

**Issue**: Cannot move or rename files

**Solution**:
1. Ensure you have write permissions to both source and destination
2. Check if files are open in another application
3. Try running with elevated permissions (not recommended as general practice)

## Performance Tips

1. **First Run**: Do a dry-run to verify categorization before executing
2. **Batch Processing**: For large folders (1000+ files), process in smaller batches
3. **Model Selection**: llama3.3 provides good balance of speed and accuracy
4. **Concurrent Requests**: Adjust based on your system (2-5 is typically optimal)

## Limitations

- Maximum file size: 100MB (configurable)
- Content truncated to 5000 characters for LLM processing
- OCR accuracy depends on image quality
- Requires Ollama to be running locally

## Roadmap

Potential future enhancements:

- [ ] Web UI for drag-and-drop organization
- [ ] Watch mode for automatic organization of new files
- [ ] Undo feature to rollback changes
- [ ] Custom category definitions
- [ ] Duplicate detection and deduplication
- [ ] Cloud backup integration
- [ ] Image similarity clustering

## License

MIT License - see LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Acknowledgments

- Built with [Ollama](https://ollama.ai) for local LLM inference
- Uses [pymupdf4llm](https://github.com/pymupdf/pymupdf4llm) for PDF extraction
- Powered by [Click](https://click.palletsprojects.com/) and [Rich](https://rich.readthedocs.io/) for CLI

## Support

For issues, questions, or suggestions, please open an issue on GitHub.
