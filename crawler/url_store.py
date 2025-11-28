from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional, Tuple


class UrlStore:
    def __init__(self, slug: str, base_dir: Path | str = "stored_urls"):
        self.slug = slug
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.urls_file = self.base_dir / f"{slug}_urls.txt"
        self.cursor_file = self.base_dir / f"{slug}_urls_cursor.txt"

    def read_urls(self) -> List[str]:
        if not self.urls_file.exists():
            return []
        with self.urls_file.open("r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]

    def save_urls(self, urls: Iterable[str], overwrite: bool = True) -> int:
        """Persist URLs and return the total count stored."""
        if overwrite:
            merged: list[str] = []
            seen: set[str] = set()
        else:
            merged = self.read_urls()
            seen = set(merged)

        for url in urls:
            if url and url not in seen:
                merged.append(url)
                seen.add(url)

        with self.urls_file.open("w", encoding="utf-8") as f:
            for url in merged:
                f.write(f"{url}\n")
        return len(merged)

    def save_cursor(self, index: int, url: str) -> None:
        with self.cursor_file.open("w", encoding="utf-8") as f:
            f.write(f"{index}\t{url}\n")

    def load_cursor(self) -> Tuple[Optional[int], Optional[str]]:
        if not self.cursor_file.exists():
            return None, None
        raw = self.cursor_file.read_text(encoding="utf-8").strip()
        if not raw:
            return None, None
        parts = raw.split("\t", 1)
        try:
            index = int(parts[0])
        except ValueError:
            return None, None
        url = parts[1] if len(parts) > 1 else None
        return index, url

    def clear_cursor(self) -> None:
        if self.cursor_file.exists():
            self.cursor_file.unlink()
