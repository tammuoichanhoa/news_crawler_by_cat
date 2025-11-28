from __future__ import annotations

import logging
import time
from typing import Optional

import requests

LOGGER = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": "NewsCrawler/0.1 (+https://example.com; contact=admin@example.com)",
}


class HttpFetcher:
    def __init__(self, delay: float = 0.0, timeout: float = 15.0, headers: Optional[dict] = None):
        self.delay = delay
        self.timeout = timeout
        self.session = requests.Session()
        self.headers = headers or DEFAULT_HEADERS

    def get(self, url: str) -> str:
        if self.delay:
            time.sleep(self.delay)
        LOGGER.debug("Fetching %s", url)
        response = self.session.get(url, headers=self.headers, timeout=self.timeout)
        response.raise_for_status()
        return response.text

