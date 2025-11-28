from __future__ import annotations

import logging
from typing import Iterable, List, Optional, Set
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .config import CategoryConfig, NewspaperConfig
from .fetcher import HttpFetcher
from .url_store import UrlStore

LOGGER = logging.getLogger(__name__)


class UrlCollector:
    def __init__(self, config: NewspaperConfig, fetcher: HttpFetcher, store: UrlStore):
        self.config = config
        self.fetcher = fetcher
        self.store = store

    def collect(
        self,
        max_pages: Optional[int] = None,
        stop_if_empty: bool = True,
        overwrite: bool = False,
    ) -> List[str]:
        collected: List[str] = []
        seen: Set[str] = set()

        for category in self.config.categories:
            LOGGER.info("Collecting URLs for category %s", category.id)
            category_max = max_pages or category.max_pages
            page = category.start_page
            empty_hits = 0

            while True:
                if category_max and page > category_max:
                    break
                listing_url = category.build_page_url(self.config.base_url, page)
                try:
                    html = self.fetcher.get(listing_url)
                except Exception as exc:
                    LOGGER.warning("Failed to fetch %s: %s", listing_url, exc)
                    break

                links = list(self._extract_links(html))
                LOGGER.info("Page %s - found %s links", listing_url, len(links))

                new_links = []
                for link in links:
                    absolute = urljoin(self.config.base_url, link)
                    if absolute in seen:
                        continue
                    seen.add(absolute)
                    collected.append(absolute)
                    new_links.append(absolute)

                if not new_links:
                    empty_hits += 1
                else:
                    empty_hits = 0

                if stop_if_empty and empty_hits >= 2:
                    break
                page += 1

        total = self.store.save_urls(collected, overwrite=overwrite)
        LOGGER.info("Stored %s URLs for %s", total, self.config.slug)
        return collected

    def _extract_links(self, html: str) -> Iterable[str]:
        soup = BeautifulSoup(html, "html.parser")
        listing = self.config.listing

        for tag in soup.select(listing.article_link_selector):
            href = tag.get(listing.article_link_attr)
            if not href:
                continue
            if listing.link_normalizer:
                href = listing.link_normalizer(href)
            if listing.link_filter and not listing.link_filter(href):
                continue
            yield href
