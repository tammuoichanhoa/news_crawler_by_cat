from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Sequence
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag
from sqlalchemy.orm import Session

from crawl_posts import BASE_URL, DEFAULT_HEADERS, RateLimitedSession
from db.models import Article, ArticleImage, ArticleVideo

LOGGER = logging.getLogger(__name__)

PUBLISH_DATE_RE = re.compile(
    r"(?P<hour>\d{1,2}):(?P<minute>\d{2}).*?(?P<day>\d{1,2})/(?P<month>\d{1,2})/(?P<year>\d{4})"
)


@dataclass(slots=True)
class ArticleParserResult:
    url: str
    title: str
    description: Optional[str]
    content: str
    category_id: Optional[str]
    category_name: Optional[str]
    tags: Sequence[str]
    publish_date: Optional[datetime]
    images: Sequence[str]
    videos: Sequence[str]


def iter_crawled_post_files(directory: Path) -> Iterator[Path]:
    """Yield crawl result files in deterministic order."""
    for path in sorted(directory.glob("*.json")):
        if path.is_file():
            yield path


def load_crawled_file(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def normalize_media_source(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return urljoin(BASE_URL, value.strip())


def parse_publish_date(raw_text: Optional[str]) -> Optional[datetime]:
    if not raw_text:
        return None
    cleaned = re.sub(r"\s+", " ", raw_text).strip()
    match = PUBLISH_DATE_RE.search(cleaned)
    if not match:
        return None
    groups = match.groupdict()
    try:
        return datetime(
            int(groups["year"]),
            int(groups["month"]),
            int(groups["day"]),
            int(groups["hour"]),
            int(groups["minute"]),
        )
    except ValueError:
        return None


def extract_category_slug(href: Optional[str]) -> Optional[str]:
    if not href:
        return None
    slug = urljoin(BASE_URL, href).split(BASE_URL.rstrip("/"))[-1]
    slug = slug.strip().strip("/")
    return slug or None


def text_or_none(element: Optional[Tag]) -> Optional[str]:
    if not element:
        return None
    text = element.get_text(" ", strip=True)
    return text or None


def extract_plain_text(element: Optional[Tag]) -> str:
    """Return visible text content without HTML tags or empty lines."""
    if not element:
        return ""
    text = element.get_text("\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


class ArticleCrawler:
    """Crawl article detail pages and persist them to the database."""

    def __init__(
        self,
        *,
        session: Session,
        client: Optional[RateLimitedSession] = None,
        delay_seconds: float = 10.0,
    ) -> None:
        self.session = session
        self.client = client or RateLimitedSession(delay_seconds=delay_seconds)
        self._seen_urls: set[str] = set()
        self._inserted = 0
        self._skipped = 0
        self._failed = 0

    @property
    def stats(self) -> dict:
        return {
            "inserted": self._inserted,
            "skipped": self._skipped,
            "failed": self._failed,
        }

    def crawl_directory(
        self,
        directory: Path,
        *,
        max_articles: Optional[int] = None,
    ) -> None:
        for json_path in iter_crawled_post_files(directory):
            file_payload = load_crawled_file(json_path)
            category_code = file_payload.get("category_code")
            category_name_hint = file_payload.get("category_name")
            posts = file_payload.get("posts") or []
            LOGGER.info(
                "Processing %s with %s posts (category=%s)",
                json_path.name,
                len(posts),
                category_code,
            )
            for post in posts:
                if max_articles is not None and self._inserted >= max_articles:
                    return
                url = post.get("url")
                if not url:
                    continue
                if url in self._seen_urls:
                    continue
                self._seen_urls.add(url)
                try:
                    if self._article_exists(url):
                        self._skipped += 1
                        continue
                    html = self._fetch(url)
                    parsed = self._parse_article(
                        html,
                        url=url,
                        default_category_code=category_code,
                        category_name_hint=category_name_hint,
                    )
                    if not parsed.title or not parsed.content:
                        LOGGER.warning("Missing mandatory fields for %s, skipping.", url)
                        self._failed += 1
                        continue
                    self._save_article(parsed)
                    self._inserted += 1
                except Exception as exc:  # pylint: disable=broad-except
                    self._failed += 1
                    LOGGER.exception("Failed to crawl %s: %s", url, exc)

    def _fetch(self, url: str) -> str:
        response = self.client.get(url, headers=DEFAULT_HEADERS)
        response.raise_for_status()
        return response.text

    def _article_exists(self, url: str) -> bool:
        return (
            self.session.query(Article.id)
            .filter(Article.url == url)
            .first()
            is not None
        )

    def _parse_article(
        self,
        html: str,
        *,
        url: str,
        default_category_code: Optional[str],
        category_name_hint: Optional[str],
    ) -> ArticleParserResult:
        soup = BeautifulSoup(html, "html.parser")

        title = text_or_none(
            soup.select_one("article .news-detail__title") or soup.select_one("h1")
        )

        category_link = soup.select_one("article a.post-meta")
        category_name = text_or_none(
            category_link.select_one("span") if category_link else None
        ) or category_name_hint
        category_id = (
            extract_category_slug(category_link.get("href"))
            if category_link
            else default_category_code
        ) or default_category_code

        publish_span = None
        for candidate in soup.select("article .news-detail__head span"):
            if PUBLISH_DATE_RE.search(candidate.get_text()):
                publish_span = candidate
                break
        publish_date = parse_publish_date(text_or_none(publish_span))

        sapo_div = soup.select_one("#news-detail .news_detail_sapo")
        content_div = soup.select_one("#news-detail .news-details__content")

        sapo_text = extract_plain_text(sapo_div)
        body_text = extract_plain_text(content_div)
        description = sapo_text or None
        combined_content = "\n".join(
            [part for part in (sapo_text, body_text) if part]
        )

        tag_texts: List[str] = []
        for tag_anchor in soup.select(".news-detail__tag ul li a"):
            text = tag_anchor.get_text(strip=True)
            if text:
                tag_texts.append(text)

        images = self._extract_images([sapo_div, content_div])
        videos = self._extract_videos([content_div])

        return ArticleParserResult(
            url=url,
            title=title or "",
            description=description,
            content=combined_content,
            category_id=category_id,
            category_name=category_name,
            tags=tag_texts,
            publish_date=publish_date,
            images=images,
            videos=videos,
        )

    def _extract_images(self, containers: Iterable[Optional[Tag]]) -> List[str]:
        sources: List[str] = []
        for container in containers:
            if not container:
                continue
            for img in container.select("img"):
                candidate = img.get("src") or img.get("data-src")
                normalized = normalize_media_source(candidate)
                if normalized and normalized not in sources:
                    sources.append(normalized)
        return sources

    def _extract_videos(self, containers: Iterable[Optional[Tag]]) -> List[str]:
        sources: List[str] = []
        for container in containers:
            if not container:
                continue
            for selector in ("video", "iframe", "source"):
                for node in container.select(selector):
                    candidate = node.get("src") or node.get("data-src")
                    normalized = normalize_media_source(candidate)
                    if normalized and normalized not in sources:
                        sources.append(normalized)
        return sources

    def _save_article(self, parsed: ArticleParserResult) -> None:
        article = Article(
            title=parsed.title,
            description=parsed.description,
            content=parsed.content,
            category_id=parsed.category_id,
            category_name=parsed.category_name,
            tags=", ".join(parsed.tags) if parsed.tags else None,
            url=parsed.url,
            publish_date=parsed.publish_date,
            comments=None,
        )
        self.session.add(article)
        self.session.flush()

        for idx, image_path in enumerate(parsed.images, start=1):
            article.images.append(
                ArticleImage(image_path=image_path, sequence_number=idx)
            )

        for idx, video_path in enumerate(parsed.videos, start=1):
            article.videos.append(
                ArticleVideo(video_path=video_path, sequence_number=idx)
            )

        self.session.commit()
