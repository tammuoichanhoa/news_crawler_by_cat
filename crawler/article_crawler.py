from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from db.models import Article, ArticleImage, ArticleVideo
from db.session import session_scope

from .config import ArticlePageConfig, NewspaperConfig
from .fetcher import HttpFetcher
from .url_store import UrlStore

LOGGER = logging.getLogger(__name__)


class ArticleCrawler:
    def __init__(self, config: NewspaperConfig, fetcher: HttpFetcher, store: UrlStore):
        self.config = config
        self.fetcher = fetcher
        self.store = store

    def crawl(
        self,
        database_url: Optional[str] = None,
        resume: bool = True,
        limit: Optional[int] = None,
    ) -> Tuple[int, int]:
        urls = self.store.read_urls()
        if not urls:
            LOGGER.warning("No URLs found in %s", self.store.urls_file)
            return 0, 0

        start_index = 0
        if resume:
            cursor_index, _ = self.store.load_cursor()
            if cursor_index is not None:
                start_index = cursor_index + 1
                LOGGER.info("Resuming from index %s", start_index)

        processed = 0
        inserted = 0

        with session_scope(database_url=database_url) as session:
            for idx, url in enumerate(urls):
                if idx < start_index:
                    continue
                if limit and processed >= limit:
                    break

                processed += 1
                try:
                    html = self.fetcher.get(url)
                    payload = self._parse_article(html, url)
                    if not payload.get("title"):
                        LOGGER.warning("Missing title for %s, skipping", url)
                        continue
                    inserted += int(self._persist_article(session, payload))
                    self.store.save_cursor(idx, url)
                except Exception as exc:
                    LOGGER.exception("Failed to crawl %s: %s", url, exc)
                    continue

        return processed, inserted

    def _parse_article(self, html: str, url: str) -> Dict:
        soup = BeautifulSoup(html, "html.parser")
        article_cfg: ArticlePageConfig = self.config.article

        def text(selector: Optional[str]) -> Optional[str]:
            if not selector:
                return None
            nodes = soup.select(selector)
            if not nodes:
                return None
            if len(nodes) == 1:
                return nodes[0].get_text(" ", strip=True)
            parts = []
            for node in nodes:
                value = node.get_text(" ", strip=True)
                if value:
                    parts.append(value)
            return "\n\n".join(parts) if parts else None

        def collect_attr(selector: Optional[str], attr: str) -> List[str]:
            if not selector:
                return []
            values: List[str] = []
            for node in soup.select(selector):
                value = node.get(attr)
                if value:
                    values.append(urljoin(self.config.base_url, value))
            return values

        def parse_publish_date(raw: Optional[str]) -> Optional[datetime]:
            if not raw:
                return None
            if article_cfg.custom_publish_date_parser:
                try:
                    return article_cfg.custom_publish_date_parser(raw)
                except Exception as exc:
                    LOGGER.warning("Failed to parse publish date '%s': %s", raw, exc)
                    return None
            if article_cfg.publish_date_format:
                try:
                    return datetime.strptime(raw, article_cfg.publish_date_format)
                except ValueError:
                    return None
            return None

        publish_node = soup.select_one(article_cfg.publish_date_selector) if article_cfg.publish_date_selector else None
        publish_raw = None
        if publish_node:
            publish_raw = publish_node.get("datetime") or publish_node.get("content") or publish_node.get_text(strip=True)

        tags = []
        if article_cfg.tags_selector:
            for node in soup.select(article_cfg.tags_selector):
                tag_text = node.get_text(strip=True)
                if tag_text:
                    tags.append(tag_text)

        images = collect_attr(article_cfg.image_selector, article_cfg.image_attr)
        videos = collect_attr(article_cfg.video_selector, article_cfg.video_attr)

        category_id = self._infer_category(url)

        return {
            "url": url,
            "title": text(article_cfg.title_selector),
            "description": text(article_cfg.description_selector),
            "content": text(article_cfg.content_selector),
            "publish_date": parse_publish_date(publish_raw),
            "category_id": category_id,
            "category_name": text(article_cfg.category_name_selector) or category_id,
            "tags": article_cfg.tags_separator.join(tags) if tags else None,
            "comments": None,
            "images": images,
            "videos": videos,
        }

    def _persist_article(self, session: Session, payload: Dict) -> bool:
        if session.query(Article).filter(Article.url == payload["url"]).first():
            LOGGER.info("Skip existing article %s", payload["url"])
            return False

        article = Article(
            title=payload.get("title") or "",
            description=payload.get("description"),
            content=payload.get("content"),
            category_id=payload.get("category_id"),
            category_name=payload.get("category_name"),
            comments=payload.get("comments"),
            tags=payload.get("tags"),
            url=payload.get("url"),
            publish_date=payload.get("publish_date"),
        )

        for idx, img in enumerate(payload.get("images", []), start=1):
            article.images.append(ArticleImage(image_path=img, sequence_number=idx))
        for idx, vid in enumerate(payload.get("videos", []), start=1):
            article.videos.append(ArticleVideo(video_path=vid, sequence_number=idx))

        session.add(article)
        return True

    def _infer_category(self, url: str) -> Optional[str]:
        for category in self.config.categories:
            if category.path and category.path.strip("/") in url:
                return category.id
        return None
