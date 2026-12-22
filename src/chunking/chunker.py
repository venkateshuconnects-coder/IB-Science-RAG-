import re
from typing import Iterable


def clean_text(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    return text.strip()


def split_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> list[str]:
    text = clean_text(text)
    if len(text) <= chunk_size:
        return [text] if text else []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            min_break = start + chunk_size // 2
            paragraph_break = text.rfind("\n\n", start, end)
            sentence_break = max(
                text.rfind(". ", start, end),
                text.rfind("? ", start, end),
                text.rfind("! ", start, end),
            )
            break_at = paragraph_break if paragraph_break >= min_break else sentence_break
            if break_at >= min_break:
                end = break_at + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break
        next_start = end - overlap
        start = next_start if next_start > start else end

    return chunks


def chunk_pages(pages: Iterable[dict], chunk_size: int = 1200, overlap: int = 200) -> list[dict]:
    chunks = []
    for page in pages:
        for part_number, text in enumerate(split_text(page["text"], chunk_size, overlap), start=1):
            chunks.append({
                **page,
                "text": text,
                "part": part_number,
            })
    return chunks