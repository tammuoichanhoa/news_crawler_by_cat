## Overview

This project contains a two-phase crawler tailored for `https://baobacninhtv.vn`:

1. **Category crawler (`crawl_posts.py`)** – reads saved category URLs, crawls each landing page and its paginated API, and writes normalized article URLs into JSON files under `stored_urls/crawled_posts/`.
2. **Article crawler (`main.py` + `crawler/article_crawler.py`)** – parses each stored JSON file, downloads article detail pages with a rate-limited HTTP client, extracts metadata/media, and persists the result set into a PostgreSQL database via SQLAlchemy models (`db/models.py`).

The repository already includes example category HTML dumps and crawl outputs inside `docs/` and `stored_urls/` to aid development.

## Project structure

| Path | Purpose |
| --- | --- |
| `crawl_posts.py` | Entry point for category crawling CLI. |
| `crawler/article_crawler.py` | Article parser, downloader, persistence helpers. |
| `main.py` | CLI that wires DB sessions and invokes the article crawler. |
| `db/models.py` | SQLAlchemy models (articles, images, videos) using UUIDv7 primary keys. |
| `db/session.py` | Session factory and context manager that read `DATABASE_URL` from `.env`. |
| `stored_urls/` | Input category seeds and crawler outputs written per category slug. |
| `docs/` | Notes, saved HTML, sitemap snippets referenced during development. |

## Requirements

- Python 3.10+
- PostgreSQL instance reachable via SQLAlchemy
- Recommended Python packages:
  ```
  pip install requests beautifulsoup4 sqlalchemy psycopg2-binary python-dotenv uuid-utils
  ```

## Configuration

1. Create a virtual environment and install the dependencies listed above.
2. Create or edit `.env` and provide your connection string:
   ```
   DATABASE_URL=postgresql://crawl:crawl@localhost:5432/vietnamese_news_db
   ```
   `db/session.py` loads this file automatically through `python-dotenv`.
3. Ensure the database user has permission to create tables; `db/models.Base.metadata.create_all()` runs automatically the first time the article crawler connects.

## Preparing category seeds

1. Place one URL per line inside files under `stored_urls/` (e.g., `stored_urls/categories.txt`). JSON files that contain nested structures of URLs are also supported.
2. Acceptable URL forms:
   - Full URLs such as `https://baobacninhtv.vn/category/chinh-tri`
   - Site-relative paths such as `/category/chinh-tri`.
3. The category crawler normalizes schemes/hosts and drops duplicates automatically.

## Running the category crawler

```bash
python crawl_posts.py \
  --stored-dir stored_urls \
  --output-dir stored_urls/crawled_posts \
  --delay 10 \
  --max-pages 5        # optional: limit pagination to speed up tests
```

- Each category produces a `{slug}.json` file with `category_url`, `category_code`, `total_posts`, and a sorted `posts` list (`post_id`, `url`).
- Respect the default 10 second delay (per robots.txt); override `--delay` only when testing offline.

## Running the article crawler

```bash
python main.py \
  --crawled-dir stored_urls/crawled_posts \
  --database-url postgresql://crawl:crawl@localhost:5432/vietnamese_news_db \
  --delay 10 \
  --max-articles 20 \
  --log-level INFO \
  --echo          # optional: log SQLAlchemy statements
```

- `--database-url` overrides `DATABASE_URL`; omit it to rely on `.env`.
- `--max-articles` is useful for smoke tests; omit to process every new article.
- The crawler skips URLs already present in the database and commits each article with its media assets.
- Successful runs log `inserted/skipped/failed` statistics.

## Data model overview

- `articles` – textual metadata (title, description, HTML content, category IDs/names, publish date, tags, canonical URL).
- `article_images` – ordered media paths extracted from `<img>` tags.
- `article_videos` – ordered media paths extracted from `<video>`, `<iframe>`, `<source>` tags.

All primary/foreign keys use UUIDv7 for temporal ordering. Relationships cascade deletes so removing an article also removes its media records.

## Troubleshooting tips

- Use `LOG_LEVEL=DEBUG python main.py ...` to print verbose crawler logs.
- Inspect intermediate JSON artifacts under `stored_urls/crawled_posts` before hitting the DB if you need to verify category coverage.
- When iterating on the HTML parser, the saved `docs/*.html` snapshots can be loaded from disk to reproduce parsing edge cases without network traffic.

## Next steps

1. Add automated tests (e.g., pytest fixtures that feed saved HTML fragments to `ArticleCrawler._parse_article`).
2. Containerize the crawl workflow or wire it into task schedulers such as cron/Airflow once it proves stable.
3. Push crawled article data to downstream pipelines (search, analytics, etc.) after verifying DB schema meets your needs.
