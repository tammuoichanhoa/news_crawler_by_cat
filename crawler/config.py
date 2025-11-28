from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Optional
from urllib.parse import urljoin


@dataclass
class CategoryConfig:
    id: str
    path: str
    custom_page_builder: Optional[Callable[[str, int], str]] = None
    pagination_param: str = "page"
    pagination_template: Optional[str] = None
    start_page: int = 1
    max_pages: Optional[int] = None

    def build_page_url(self, base_url: str, page: int) -> str:
        """Build a listing URL for the given page."""
        if self.custom_page_builder:
            return self.custom_page_builder(base_url, page)
        if page == self.start_page:
            return urljoin(base_url, self.path)
        if self.pagination_template:
            return urljoin(base_url, self.pagination_template.format(page=page, path=self.path))
        base = urljoin(base_url, self.path)
        separator = "&" if "?" in base else "?"
        return f"{base}{separator}{self.pagination_param}={page}"


@dataclass
class ListingPageConfig:
    article_link_selector: str
    article_link_attr: str = "href"
    link_filter: Optional[Callable[[str], bool]] = None
    link_normalizer: Optional[Callable[[str], str]] = None


@dataclass
class ArticlePageConfig:
    title_selector: str
    description_selector: Optional[str] = None
    content_selector: Optional[str] = None
    publish_date_selector: Optional[str] = None
    publish_date_format: Optional[str] = None
    category_name_selector: Optional[str] = None
    tags_selector: Optional[str] = None
    tags_separator: str = ","
    image_selector: Optional[str] = None
    image_attr: str = "src"
    video_selector: Optional[str] = None
    video_attr: str = "src"
    comments_selector: Optional[str] = None
    custom_publish_date_parser: Optional[Callable[[str], datetime]] = None


@dataclass
class NewspaperConfig:
    slug: str
    base_url: str
    categories: List[CategoryConfig] = field(default_factory=list)
    listing: ListingPageConfig = field(default_factory=ListingPageConfig)
    article: ArticlePageConfig = field(default_factory=ArticlePageConfig)
    default_delay: float = 0.0


def _example_news() -> NewspaperConfig:
    """Example config showing how to plug in a new newspaper."""
    return NewspaperConfig(
        slug="example_news",
        base_url="https://example.com",
        categories=[
            CategoryConfig(
                id="tech",
                path="/tech",
                pagination_template="/tech?page={page}",
                max_pages=3,
            ),
            CategoryConfig(
                id="politics",
                path="/politics",
                pagination_template="/politics?page={page}",
                max_pages=2,
            ),
        ],
        listing=ListingPageConfig(
            article_link_selector="article h2 a",
            article_link_attr="href",
        ),
        article=ArticlePageConfig(
            title_selector="h1.article-title",
            description_selector=".article-description",
            content_selector=".article-content",
            publish_date_selector="time[datetime]",
            publish_date_format="%Y-%m-%dT%H:%M:%S",
            category_name_selector=".breadcrumb .category",
            tags_selector=".tags a",
            image_selector=".article-content img",
            video_selector=".article-content video source",
        ),
        default_delay=1.0,
    )


def _baophutho_token(page: int) -> str:
    """Token required for /ajax/cate pagination on baophutho.vn."""
    digest = hashlib.md5(f"{page}@vl;".encode("utf-8")).hexdigest()
    return digest[5:25]


def _baophutho_page_builder(category_id: int, path: str) -> Callable[[str, int], str]:
    def build(base_url: str, page: int) -> str:
        if page == 1:
            return urljoin(base_url, path)
        token = _baophutho_token(page)
        return urljoin(base_url, f"/ajax/cate/{category_id}?p={page}&k={token}")

    return build


def _baophutho() -> NewspaperConfig:
    """baophutho.vn config with AJAX pagination."""
    categories = [
        ("phu-tho-24h", "/phu-tho-24h", 3),
        ("phong-vi-dat-to", "/phong-vi-dat-to", 5),
        ("chinh-tri", "/chinh-tri", 2),
        ("van-hoa-xa-hoi", "/van-hoa-xa-hoi", 4),
        ("kinh-te", "/kinh-te", 6),
        ("giao-duc", "/giao-duc", 46),
        ("y-te", "/y-te", 47),
        ("quoc-te", "/quoc-te", 28),
        ("quoc-phong-an-ninh", "/quoc-phong-an-ninh", 10),
        ("giai-tri", "/giai-tri", 12),
    ]

    return NewspaperConfig(
        slug="baophutho",
        base_url="https://baophutho.vn",
        categories=[
            CategoryConfig(
                id=cat_id,
                path=path,
                custom_page_builder=_baophutho_page_builder(category_numeric, path),
            )
            for cat_id, path, category_numeric in categories
        ],
        listing=ListingPageConfig(
            article_link_selector="article h3 a",
        ),
        article=ArticlePageConfig(
            title_selector="h1.pTitle",
            description_selector=".pHead",
            content_selector="#dcontent",
            publish_date_selector="meta[property='article:published_time']",
            publish_date_format="%Y-%m-%dT%H:%M:%S%z",
            tags_selector=".boxtags a",
            tags_separator=", ",
            image_selector="#dcontent img",
        ),
        default_delay=0.5,
    )


def build_configs() -> Dict[str, NewspaperConfig]:
    """Register all newspaper configs here."""
    return {
        "baophutho": _baophutho(),
        "example_news": _example_news(),
        # Add new newspaper configs here.
    }


CRAWLER_CONFIGS: Dict[str, NewspaperConfig] = build_configs()
