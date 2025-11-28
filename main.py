from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from crawler.article_crawler import ArticleCrawler
from crawler.config import CRAWLER_CONFIGS, NewspaperConfig
from crawler.fetcher import HttpFetcher
from crawler.url_collector import UrlCollector
from crawler.url_store import UrlStore


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crawler kien truc hoa theo tung bao")
    parser.add_argument("--site", required=True, help="Slug cua bao, khai bao trong crawler/config.py")
    parser.add_argument("--delay", type=float, help="Delay giua cac request (s)")
    parser.add_argument("--stored-dir", type=Path, default=Path("stored_urls"), help="Thu muc luu danh sach URL va cursor")
    parser.add_argument("--database-url", type=str, default=None, help="Database URL, mac dinh lay tu .env")
    parser.add_argument("--log-level", default="INFO", help="Log level, vi du INFO/DEBUG")

    subparsers = parser.add_subparsers(dest="command", required=True)

    collect = subparsers.add_parser("collect-urls", help="B1: crawl tat ca URL bai bao theo category + phan trang")
    collect.add_argument("--max-pages", type=int, help="Gioi han so trang moi category (uu tien hon config)")
    collect.add_argument("--overwrite", action="store_true", help="Ghi de file URL thay vi merge")
    collect.add_argument(
        "--keep-going",
        action="store_true",
        help="Tiep tuc crawl du gap 2 trang trong lien tiep",
    )

    crawl = subparsers.add_parser("crawl-articles", help="B2: crawl noi dung tung bai va ghi DB")
    crawl.add_argument("--limit", type=int, help="Gioi han so URL xu ly")
    crawl.add_argument("--resume", dest="resume", action="store_true", default=True, help="Doc cursor de tiep tuc")
    crawl.add_argument("--no-resume", dest="resume", action="store_false", help="Bo qua cursor, crawl tu dau")

    return parser.parse_args()


def load_config(site: str) -> NewspaperConfig:
    config = CRAWLER_CONFIGS.get(site)
    if not config:
        available = ", ".join(CRAWLER_CONFIGS)
        raise SystemExit(f"Site '{site}' khong tim thay trong crawler/config.py. Danh sach: {available}")
    return config


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def main() -> None:
    args = parse_args()
    configure_logging(args.log_level)
    config = load_config(args.site)

    delay = args.delay if args.delay is not None else config.default_delay
    fetcher = HttpFetcher(delay=delay)
    store = UrlStore(config.slug, base_dir=args.stored_dir)

    if args.command == "collect-urls":
        collector = UrlCollector(config, fetcher, store)
        collector.collect(
            max_pages=args.max_pages,
            stop_if_empty=not args.keep_going,
            overwrite=args.overwrite,
        )
    elif args.command == "crawl-articles":
        crawler = ArticleCrawler(config, fetcher, store)
        processed, inserted = crawler.crawl(
            database_url=args.database_url,
            resume=args.resume,
            limit=args.limit,
        )
        logging.info("Da xu ly %s URL, them moi %s bai", processed, inserted)
    else:
        sys.exit("Command khong hop le")


if __name__ == "__main__":
    main()
