"""Command-line interface for file sorter."""

import asyncio
import logging
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

from file_sorter.config import config
from file_sorter.core.scanner import FileScanner
from file_sorter.core.extractor import ContentExtractor
from file_sorter.core.classifier import LLMClassifier
from file_sorter.core.renamer import IntelligentRenamer
from file_sorter.core.organizer import FileOrganizer

console = Console()
logger = logging.getLogger(__name__)


@click.group()
@click.option("--debug", is_flag=True, help="Enable debug logging")
def cli(debug: bool):
    """File Sorter - Intelligent file organization using local LLM."""
    if debug:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)


@cli.command()
@click.argument("folder", type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option("--execute", is_flag=True, help="Actually move files (default is dry-run)")
@click.option("--model", default=None, help=f"Ollama model to use (default: {config.OLLAMA_MODEL})")
@click.option("--output", "-o", default=None, help="Output directory for organized files (default: folder/organized)")
@click.option("--recursive/--no-recursive", default=True, help="Scan subdirectories recursively")
@click.option("--no-vision", is_flag=True, help="Disable vision model for images (use OCR only)")
def organize(
    folder: str,
    execute: bool,
    model: Optional[str],
    output: Optional[str],
    recursive: bool,
    no_vision: bool,
):
    """Organize files in FOLDER by content and topic.

    By default, runs in dry-run mode to preview changes.
    Use --execute to actually move files.
    """
    asyncio.run(_organize(folder, execute, model, output, recursive, no_vision))


async def _organize(
    folder: str,
    execute: bool,
    model: Optional[str],
    output: Optional[str],
    recursive: bool,
    no_vision: bool,
):
    """Internal async organize implementation."""
    folder_path = Path(folder).resolve()

    # Determine output directory
    if output:
        output_path = Path(output).resolve()
    else:
        output_path = folder_path / "organized"

    # Override vision model setting if --no-vision flag is used
    original_vision_setting = config.ENABLE_VISION_MODEL
    if no_vision:
        config.ENABLE_VISION_MODEL = False

    console.print(f"\n[bold cyan]File Sorter[/bold cyan]")
    console.print(f"Source: {folder_path}")
    console.print(f"Destination: {output_path}")
    console.print(f"Mode: {'[bold green]EXECUTE[/bold green]' if execute else '[bold yellow]DRY-RUN[/bold yellow]'}")
    if no_vision:
        console.print(f"Vision: [yellow]Disabled (OCR only)[/yellow]")
    console.print()

    # Stage 1: Scan
    console.print("[bold]Stage 1:[/bold] Scanning for files...")
    scanner = FileScanner(folder_path)
    files = scanner.find_files(recursive=recursive)

    if not files:
        console.print("[yellow]No files found to process.[/yellow]")
        return

    console.print(f"Found [bold]{len(files)}[/bold] files to process\n")

    # Stage 2: Extract content
    console.print("[bold]Stage 2:[/bold] Extracting content...")
    extractor = ContentExtractor()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Extracting...", total=len(files))

        for file_meta in files:
            extractor.extract(file_meta)
            progress.update(task, advance=1)

    processable = [f for f in files if f.is_processable]
    console.print(f"Extracted content from [bold]{len(processable)}[/bold] files\n")

    # Stage 3: Classify
    console.print("[bold]Stage 3:[/bold] Classifying files...")
    classifier = LLMClassifier(model=model)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Classifying...", total=len(files))

        # Process in batches for progress updates
        batch_size = config.CONCURRENT_REQUESTS
        for i in range(0, len(files), batch_size):
            batch = files[i : i + batch_size]
            await classifier.classify_batch(batch)
            progress.update(task, advance=len(batch))

    console.print(f"Classified [bold]{len(files)}[/bold] files\n")

    # Stage 3b: Generate names
    console.print("[bold]Stage 3b:[/bold] Generating intelligent filenames...")
    renamer = IntelligentRenamer(model=model)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Renaming...", total=len(files))

        # Process in batches
        for i in range(0, len(files), batch_size):
            batch = files[i : i + batch_size]
            await renamer.rename_batch(batch)
            progress.update(task, advance=len(batch))

    console.print(f"Generated names for [bold]{len(files)}[/bold] files\n")

    # Stage 4: Organize
    console.print("[bold]Stage 4:[/bold] Organizing files...")
    organizer = FileOrganizer(output_path, dry_run=not execute)
    moves, category_counts = organizer.organize(files)

    # Display results
    console.print(f"\n[bold green]Summary:[/bold green]")
    console.print(f"Total files: {len(files)}")
    console.print(f"Files to organize: {len(moves)}\n")

    # Category breakdown
    if category_counts:
        table = Table(title="Categories")
        table.add_column("Category", style="cyan")
        table.add_column("Count", style="magenta", justify="right")

        for category, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True):
            table.add_row(category, str(count))

        console.print(table)
        console.print()

    # Preview moves
    if moves and not execute:
        console.print("[bold yellow]Preview of moves (dry-run):[/bold yellow]")
        for i, (source, dest) in enumerate(moves[:10], 1):
            console.print(f"{i}. {source.name} → {dest.relative_to(output_path)}")

        if len(moves) > 10:
            console.print(f"... and {len(moves) - 10} more\n")

        console.print("[yellow]Run with --execute to actually move files[/yellow]")
    elif execute:
        console.print("[bold green]Files organized successfully![/bold green]")

    # Restore original vision setting
    config.ENABLE_VISION_MODEL = original_vision_setting


@cli.command()
@click.argument("folder", type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option("--execute", is_flag=True, help="Actually rename files (default is dry-run)")
@click.option("--model", default=None, help=f"Ollama model to use (default: {config.OLLAMA_MODEL})")
@click.option("--recursive/--no-recursive", default=True, help="Scan subdirectories recursively")
@click.option("--no-vision", is_flag=True, help="Disable vision model for images (use OCR only)")
def rename(
    folder: str,
    execute: bool,
    model: Optional[str],
    recursive: bool,
    no_vision: bool,
):
    """Rename files in FOLDER based on content (no reorganization).

    By default, runs in dry-run mode to preview changes.
    Use --execute to actually rename files.
    """
    asyncio.run(_rename(folder, execute, model, recursive, no_vision))


async def _rename(
    folder: str,
    execute: bool,
    model: Optional[str],
    recursive: bool,
    no_vision: bool,
):
    """Internal async rename implementation."""
    folder_path = Path(folder).resolve()

    # Override vision model setting if --no-vision flag is used
    original_vision_setting = config.ENABLE_VISION_MODEL
    if no_vision:
        config.ENABLE_VISION_MODEL = False

    console.print(f"\n[bold cyan]File Renamer[/bold cyan]")
    console.print(f"Folder: {folder_path}")
    console.print(f"Mode: {'[bold green]EXECUTE[/bold green]' if execute else '[bold yellow]DRY-RUN[/bold yellow]'}")
    if no_vision:
        console.print(f"Vision: [yellow]Disabled (OCR only)[/yellow]")
    console.print()

    # Scan
    console.print("[bold]Stage 1:[/bold] Scanning for files...")
    scanner = FileScanner(folder_path)
    files = scanner.find_files(recursive=recursive)

    if not files:
        console.print("[yellow]No files found to process.[/yellow]")
        return

    console.print(f"Found [bold]{len(files)}[/bold] files\n")

    # Extract
    console.print("[bold]Stage 2:[/bold] Extracting content...")
    extractor = ContentExtractor()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Extracting...", total=len(files))

        for file_meta in files:
            extractor.extract(file_meta)
            progress.update(task, advance=1)

    console.print(f"Extracted content from [bold]{len([f for f in files if f.is_processable])}[/bold] files\n")

    # Generate names
    console.print("[bold]Stage 3:[/bold] Generating intelligent filenames...")
    renamer = IntelligentRenamer(model=model)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Renaming...", total=len(files))

        batch_size = config.CONCURRENT_REQUESTS
        for i in range(0, len(files), batch_size):
            batch = files[i : i + batch_size]
            await renamer.rename_batch(batch)
            progress.update(task, advance=len(batch))

    console.print()

    # Rename
    organizer = FileOrganizer(folder_path, dry_run=not execute)
    renames, count = organizer.rename_only(files)

    # Display results
    console.print(f"\n[bold green]Summary:[/bold green]")
    console.print(f"Files to rename: {count}\n")

    # Preview renames
    if renames and not execute:
        console.print("[bold yellow]Preview of renames (dry-run):[/bold yellow]")
        for i, (source, dest) in enumerate(renames[:10], 1):
            console.print(f"{i}. {source.name} → {dest.name}")

        if len(renames) > 10:
            console.print(f"... and {len(renames) - 10} more\n")

        console.print("[yellow]Run with --execute to actually rename files[/yellow]")
    elif execute:
        console.print("[bold green]Files renamed successfully![/bold green]")

    # Restore original vision setting
    config.ENABLE_VISION_MODEL = original_vision_setting


if __name__ == "__main__":
    cli()
