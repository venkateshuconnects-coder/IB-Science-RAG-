from pathlib import Path


def format_source(metadata: dict) -> str:
    return (
        f"{metadata['filename']} - {metadata['theme']} "
        f"(page {metadata['page']})"
    )


def resolve_path(base_dir: Path, configured: str) -> Path:
    path = Path(configured)
    return path if path.is_absolute() else base_dir / path