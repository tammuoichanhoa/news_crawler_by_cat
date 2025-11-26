#!/usr/bin/env python3
"""
Crawl article URLs from https://baobacninhtv.vn categories stored in stored_urls.

The crawler follows the workflow documented in docs/baobacninhtv_crawl_plan.md:
1. Read saved category URLs from files under stored_urls/.
2. Fetch each category landing page to capture featured articles and pagination metadata.
3. Issue paginated API calls via /api/data/{category_code}/?pageSize=..&pageNumber=..
4. Extract article links that contain postid{ID}.bbg, de-duplicate by post ID,
   and save them as JSON under stored_urls/crawled_posts/.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://baobacninhtv.vn"
BASE_DOMAIN = urlparse(BASE_URL).netloc
ALLOWED_HOSTS = {BASE_DOMAIN, f"www.{BASE_DOMAIN}"}
POST_ID_RE = re.compile(r"postid(\d+)\.bbg", re.IGNORECASE)
DEFAULT_HEADERS = {
    "User-Agent": "news-crawler/0.1 (+https://baobacninhtv.vn)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


@dataclass
class CategorySeed:
    url: str
    source_file: Path


class RateLimitedSession:
    """requests.Session wrapper that enforces the 10-second crawl delay."""

    def __init__(self, delay_seconds: float = 10.0) -> None:
        self._delay = max(delay_seconds, 0)
        self._next_request_ts = 0.0
        self._session = requests.Session()

    def get(self, url: str, **kwargs) -> requests.Response:
        self._respect_delay()
        headers = dict(DEFAULT_HEADERS)
        headers.update(kwargs.pop("headers", {}))
        response = self._session.get(url, headers=headers, timeout=30, **kwargs)
        response.raise_for_status()
        return response

    def _respect_delay(self) -> None:
        if self._delay <= 0:
            return

        now = time.time()
        if now < self._next_request_ts:
            time.sleep(self._next_request_ts - now)
        self._next_request_ts = time.time() + self._delay


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crawl baobacninhtv.vn article URLs from stored category URLs."
    )
    parser.add_argument(
        "--stored-dir",
        default="stored_urls",
        help="Directory that contains seed URL files (default: stored_urls)",
    )
    parser.add_argument(
        "--output-dir",
        default="stored_urls/crawled_posts",
        help="Directory where crawled URLs should be saved (default: stored_urls/crawled_posts)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=10.0,
        help="Seconds to wait between HTTP requests (default: 10, per robots.txt)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Limit the number of API pages per category (default: unlimited)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stored_dir = Path(args.stored_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    seeds = load_category_seeds(stored_dir)
    if not seeds:
        logging.warning("No category URLs found in %s", stored_dir)
        sys.exit(0)

    client = RateLimitedSession(delay_seconds=args.delay)
    for seed in seeds:
        logging.info("Crawling category %s", seed.url)
        try:
            result = crawl_category(seed.url, client, max_pages=args.max_pages)
        except Exception as exc:  # pylint: disable=broad-except
            logging.error("Failed to crawl %s: %s", seed.url, exc)
            continue

        save_category_output(output_dir, result)
        logging.info(
            "Saved %s URLs for %s into %s",
            len(result["posts"]),
            result["category_url"],
            output_dir,
        )


def load_category_seeds(directory: Path) -> List[CategorySeed]:
    seeds: List[CategorySeed] = []
    if not directory.exists():
        logging.warning("Seed directory %s does not exist.", directory)
        return seeds

    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        urls = extract_urls_from_file(path)
        for url in urls:
            seeds.append(CategorySeed(url=url, source_file=path))
    return deduplicate_seeds(seeds)


def deduplicate_seeds(seeds: Iterable[CategorySeed]) -> List[CategorySeed]:
    seen: Set[str] = set()
    unique: List[CategorySeed] = []
    for seed in seeds:
        normalized = normalize_category_url(seed.url)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        unique.append(CategorySeed(url=normalized, source_file=seed.source_file))
    return unique


def extract_urls_from_file(path: Path) -> List[str]:
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        return []

    urls: List[str] = []
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(content)
            urls.extend(flatten_json_urls(data))
        except json.JSONDecodeError:
            logging.warning("Invalid JSON in %s, falling back to line parsing.", path)

    if not urls:
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            urls.append(line)

    return urls


def flatten_json_urls(data) -> List[str]:
    urls: List[str] = []

    def _walker(value) -> None:
        if isinstance(value, str):
            urls.append(value)
        elif isinstance(value, dict):
            for nested in value.values():
                _walker(nested)
        elif isinstance(value, (list, tuple, set)):
            for nested in value:
                _walker(nested)

    _walker(data)
    return urls


def normalize_category_url(raw_url: str) -> Optional[str]:
    raw_url = (raw_url or "").strip().strip('"').strip("'")
    if not raw_url or raw_url.lower().startswith(("javascript:", "mailto:", "tel:")):
        return None

    candidate = raw_url
    if not candidate.startswith("http"):
        if not candidate.startswith("/"):
            candidate = "/" + candidate
        candidate = urljoin(BASE_URL, candidate)

    parsed = urlparse(candidate)
    host = parsed.netloc.lower()
    if host and host not in ALLOWED_HOSTS:
        return None

    cleaned = parsed._replace(scheme="https", netloc=BASE_DOMAIN, query="", fragment="")
    return urlunparse(cleaned)


def crawl_category(
    category_url: str,
    client: RateLimitedSession,
    *,
    max_pages: Optional[int] = None,
) -> Dict:
    response = client.get(category_url)
    soup = BeautifulSoup(response.text, "html.parser")

    category_code_tag = soup.select_one("#category-code")
    category_code = category_code_tag.text.strip() if category_code_tag else None

    articles: Dict[str, str] = {}
    articles.update(extract_articles_from_soup(soup))

    paginate_btn = soup.select_one("button.news-relates-paginate-btn")
    if category_code and paginate_btn:
        pagination = parse_pagination_attributes(paginate_btn)
        api_pages = fetch_api_pages(
            category_code=category_code,
            pagination=pagination,
            client=client,
            max_pages=max_pages,
        )
        for fragment in api_pages:
            fragment_soup = BeautifulSoup(fragment, "html.parser")
            fragment_articles = extract_articles_from_soup(fragment_soup)
            articles.update(fragment_articles)

    return {
        "category_url": category_url,
        "category_code": category_code,
        "posts": [
            {"post_id": post_id, "url": url}
            for post_id, url in sorted(articles.items(), key=lambda item: item[0])
        ],
    }


def extract_articles_from_soup(soup: BeautifulSoup) -> Dict[str, str]:
    articles: Dict[str, str] = {}
    for anchor in soup.find_all("a", href=True):
        article_url = normalize_article_url(anchor["href"])
        if not article_url:
            continue
        post_id = extract_post_id(article_url)
        if not post_id:
            continue
        articles.setdefault(post_id, article_url)
    return articles


def parse_pagination_attributes(button) -> Dict:
    def _int_attr(name: str, default: int) -> int:
        raw_value = button.get(name)
        try:
            return int(raw_value)
        except (TypeError, ValueError):
            return default

    return {
        "page_size": _int_attr("data-size", 27),
        "skip_id": button.get("data-skip-id") or None,
        "path": (button.get("data-path") or "").strip("/"),
        "search": button.get("data-search") or None,
    }


def fetch_api_pages(
    *,
    category_code: str,
    pagination: Dict,
    client: RateLimitedSession,
    max_pages: Optional[int],
) -> Iterator[str]:
    page = 1
    base_path = f"{category_code.strip('/')}"
    if pagination["path"]:
        base_path = f"{base_path}/{pagination['path']}"

    api_url = urljoin(BASE_URL, f"/api/data/{base_path}/")

    while True:
        if max_pages is not None and page > max_pages:
            break

        params = {
            "pageSize": pagination["page_size"],
            "pageNumber": page,
        }
        if pagination["skip_id"]:
            params["skipId"] = pagination["skip_id"]
        if pagination["search"]:
            params["param"] = pagination["search"]

        response = client.get(api_url, params=params)
        text = response.text.strip()
        if not text:
            break

        yield text
        page += 1


def normalize_article_url(href: str) -> Optional[str]:
    href = (href or "").strip()
    if not href or href.lower().startswith(("javascript:", "mailto:", "tel:")):
        return None

    candidate = urljoin(BASE_URL, href)
    parsed = urlparse(candidate)
    host = parsed.netloc.lower()
    if host and host not in ALLOWED_HOSTS:
        return None

    if not POST_ID_RE.search(parsed.path):
        return None

    cleaned = parsed._replace(scheme="https", netloc=BASE_DOMAIN, query="", fragment="")
    return urlunparse(cleaned)


def extract_post_id(url: str) -> Optional[str]:
    match = POST_ID_RE.search(url)
    return match.group(1) if match else None


def save_category_output(output_dir: Path, result: Dict) -> None:
    slug = result["category_code"] or slugify_from_url(result["category_url"])
    filename = output_dir / f"{slug}.json"
    payload = {
        "category_url": result["category_url"],
        "category_code": result["category_code"],
        "total_posts": len(result["posts"]),
        "posts": result["posts"],
    }
    filename.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def slugify_from_url(url: str) -> str:
    path = urlparse(url).path.strip("/") or "category"
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", path).strip("-")
    return slug or "category"


if __name__ == "__main__":
    main()
