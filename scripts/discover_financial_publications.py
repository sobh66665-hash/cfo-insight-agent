"""Discover candidate links from official publishers; never assert free access or publish."""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCES_FILE = ROOT / "config" / "publication_sources.json"
OUTPUT_DIR = ROOT / "data" / "publications" / "inbox"
KEYWORDS = (
    "finance", "financial", "cash flow", "working capital", "accounting",
    "audit", "risk", "governance", "tax", "valuation", "transaction",
    "economic", "economy", "outlook", "report", "publication", "research",
    "paper", "capital market", "banking", "sme", "small business",
    "productivity", "payment", "annual", "quarterly", "statistics",
)
MAX_CANDIDATES_PER_SOURCE = 8
MAX_BYTES = 2_000_000
TIMEOUT_SECONDS = 20


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self._anchor: dict[str, str] | None = None
        self._anchor_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = {key.lower(): value or "" for key, value in attrs}
        if tag.lower() == "a" and attrs_map.get("href"):
            self._anchor = {"href": attrs_map["href"]}
            self._anchor_text = []

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            cleaned = " ".join(data.split())
            if cleaned:
                self._anchor_text.append(cleaned)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._anchor is not None:
            self._anchor["title"] = " ".join(self._anchor_text).strip()
            self.links.append(self._anchor)
            self._anchor = None
            self._anchor_text = []


def is_relevant(title: str, url: str) -> bool:
    text = f"{title} {url}".lower().replace("-", " ").replace("_", " ")
    return any(keyword in text for keyword in KEYWORDS)


def same_publisher_domain(source_url: str, candidate_url: str) -> bool:
    source_host = (urlparse(source_url).hostname or "").lower().rstrip(".")
    candidate_host = (urlparse(candidate_url).hostname or "").lower().rstrip(".")
    if not source_host or not candidate_host:
        return False
    # The configured publishers use ordinary .org/.gov-style domains. Compare
    # registrable-looking last-two-label domains so www.imf.org and imf.org
    # are treated as the same publisher, while attacker.test remains separate.
    source_labels = source_host.split(".")
    candidate_labels = candidate_host.split(".")
    if len(source_labels) < 2 or len(candidate_labels) < 2:
        return False
    source_root = ".".join(source_labels[-2:])
    candidate_root = ".".join(candidate_labels[-2:])
    return source_root == candidate_root


def fetch_page(url: str) -> str:
    request = Request(
        url,
        headers={"User-Agent": "CFO-Insight-Publication-Research/1.0 (official-source discovery)"},
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type.lower():
            raise ValueError(f"Unsupported content type: {content_type}")
        payload = response.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError("Source page exceeded the configured size limit")
        charset = response.headers.get_content_charset() or "utf-8"
        return payload.decode(charset, errors="replace")


def discover_source(source: dict) -> tuple[list[dict], list[str]]:
    source_url = source["official_url"]
    errors: list[str] = []
    try:
        html = fetch_page(source_url)
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        return [], [f"{source.get('id', 'unknown')}: fetch failed ({type(exc).__name__})"]

    parser = PageParser()
    parser.feed(html)
    candidates: list[dict] = []
    seen: set[str] = set()

    for link in parser.links:
        title = " ".join(link.get("title", "").split())
        if len(title) < 12:
            continue
        absolute_url = urldefrag(urljoin(source_url, link.get("href", ""))).url
        parsed = urlparse(absolute_url)
        if parsed.scheme not in {"http", "https"} or not same_publisher_domain(source_url, absolute_url):
            continue
        if absolute_url.rstrip("/") == source_url.rstrip("/") or absolute_url in seen:
            continue
        if not is_relevant(title, absolute_url):
            continue
        seen.add(absolute_url)
        candidates.append({
            "title_original": title,
            "publisher": source.get("publisher", "Unknown publisher"),
            "source_id": source.get("id", "unknown"),
            "source_index_url": source_url,
            "original_url": absolute_url,
            "publication_date": None,
            "date_verification": "not_checked",
            "access_status": "unverified",
            "free_access_evidence": None,
            "language": "unknown",
            "topic_tags": source.get("topics", []),
            "english_introduction": None,
            "arabic_introduction": None,
            "key_takeaways": [],
            "editorial_status": "needs_review",
            "discovery_note": "Found on an official publisher index; publication details, full-text access, date, relevance, and rights still require human verification.",
        })
        if len(candidates) >= MAX_CANDIDATES_PER_SOURCE:
            break

    return candidates, errors


def main() -> int:
    with SOURCES_FILE.open("r", encoding="utf-8") as handle:
        source_config = json.load(handle)
    sources = source_config.get("sources", [])
    discovered_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    run_date = discovered_at[:10]
    all_candidates: list[dict] = []
    errors: list[str] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    for source in sources:
        if not source.get("official_url") or not source.get("publisher"):
            errors.append(f"{source.get('id', 'unknown')}: missing required source fields")
            continue
        candidates, source_errors = discover_source(source)
        errors.extend(source_errors)
        for item in candidates:
            normalized_title = re.sub(r"[^a-z0-9]+", " ", item["title_original"].lower()).strip()
            if item["original_url"] in seen_urls or normalized_title in seen_titles:
                continue
            seen_urls.add(item["original_url"])
            seen_titles.add(normalized_title)
            all_candidates.append(item)

    report = {
        "schema_version": 1,
        "run_date_utc": run_date,
        "discovered_at_utc": discovered_at,
        "run_type": "official_source_link_discovery",
        "important_limitations": [
            "This automated pass discovers candidate links only.",
            "It does not verify that the full publication is free, establish the publication date, summarize the document, or confirm copyright permissions.",
            "Every candidate remains needs_review and must not be published automatically.",
        ],
        "source_count": len(sources),
        "candidate_count": len(all_candidates),
        "fetch_errors": errors,
        "candidates": all_candidates,
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_file = OUTPUT_DIR / f"{run_date}.json"
    output_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Source pages: {len(sources)}; candidates: {len(all_candidates)}; fetch errors: {len(errors)}")
    print(f"Draft queue written to {output_file.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
