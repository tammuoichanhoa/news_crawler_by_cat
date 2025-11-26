from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from crawler.article_crawler import ArticleCrawler
from db.session import create_session_factory


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Crawl article details for URLs stored under stored_urls/crawled_posts "
            "and persist them to the configured database."
        )
    )
    parser.add_argument(
        "--crawled-dir",
        default="stored_urls/crawled_posts",
        help="Directory containing category crawl JSON files (default: stored_urls/crawled_posts).",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional SQLAlchemy database URL. Falls back to DATABASE_URL env when omitted.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=10.0,
        help="Seconds to wait between HTTP requests (default: 10 per robots.txt).",
    )
    parser.add_argument(
        "--max-articles",
        type=int,
        default=None,
        help="Limit how many new articles are inserted. Useful for smoke tests.",
    )
    parser.add_argument(
        "--echo",
        action="store_true",
        help="Enable SQLAlchemy engine echo for troubleshooting.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        help="Logging level (default: INFO).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    directory = Path(args.crawled_dir)
    if not directory.exists():
        logging.error("Crawled posts directory %s does not exist.", directory)
        return 1

    session_factory = create_session_factory(
        database_url=args.database_url,
        echo=args.echo,
    )
    session = session_factory()

    try:
        crawler = ArticleCrawler(
            session=session,
            delay_seconds=args.delay,
        )
        crawler.crawl_directory(directory, max_articles=args.max_articles)
        stats = crawler.stats
        logging.info(
            "Finished crawling. Inserted=%s skipped=%s failed=%s",
            stats["inserted"],
            stats["skipped"],
            stats["failed"],
        )
        return 0
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(main())
