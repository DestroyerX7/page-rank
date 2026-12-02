import argparse
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit

import requests
from waybackpy import WaybackMachineCDXServerAPI


USER_AGENT = "PageRankStudentProject/1.0"
WIKIPEDIA_BASE_URL = "https://en.wikipedia.org"
WIKIPEDIA_NAMESPACES = {
    "book",
    "category",
    "draft",
    "education program",
    "file",
    "gadget",
    "gadget definition",
    "help",
    "media",
    "mediawiki",
    "module",
    "portal",
    "special",
    "talk",
    "template",
    "timedtext",
    "user",
    "wikipedia",
}


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def timestamp_search_range(timestamp):
    if len(timestamp) == 4 and timestamp.isdigit():
        target = f"{timestamp}0701120000"
    elif len(timestamp) == 6 and timestamp.isdigit():
        target = f"{timestamp}15120000"
    elif len(timestamp) == 8 and timestamp.isdigit():
        target = f"{timestamp}120000"
    elif len(timestamp) == 14 and timestamp.isdigit():
        target = timestamp
    else:
        raise ValueError(
            "Use YYYY, YYYYMM, YYYYMMDD, or YYYYMMDDhhmmss timestamp format."
        )

    try:
        datetime.strptime(target, "%Y%m%d%H%M%S")
    except ValueError as exc:
        raise ValueError(f"Invalid Wayback timestamp: {timestamp}") from exc

    year = target[:4]
    return target, f"{year}0101000000", f"{year}1231235959"


def wikipedia_url(page_title):
    encoded_title = quote(page_title.replace(" ", "_"), safe="()")
    return f"{WIKIPEDIA_BASE_URL}/wiki/{encoded_title}"


def original_url_from_wayback(url):
    parsed = urlsplit(url)
    if parsed.hostname not in {"web.archive.org", "www.web.archive.org"}:
        return url

    parts = parsed.path.split("/", 3)
    if len(parts) == 4 and parts[1] == "web":
        archived_url = parts[3]
        if archived_url.startswith(("http://", "https://")):
            return archived_url
    return url


def wikipedia_title_from_link(href, base_url):
    url = original_url_from_wayback(urljoin(base_url, href))
    parsed = urlsplit(url)
    if parsed.hostname not in {"en.wikipedia.org", "www.en.wikipedia.org"}:
        return None

    if parsed.path.startswith("/wiki/"):
        title = unquote(parsed.path.removeprefix("/wiki/"))
    elif parsed.path == "/w/index.php":
        title = parse_qs(parsed.query).get("title", [None])[0]
    else:
        return None

    if not title:
        return None

    title = title.replace("_", " ")
    namespace = title.partition(":")[0].casefold()
    if ":" in title and namespace in WIKIPEDIA_NAMESPACES:
        return None
    return title


def get_link_titles(page_title, timestamp):
    """Return links from the capture nearest the target, constrained to its year."""
    target_timestamp, year_start, year_end = timestamp_search_range(timestamp)
    original_page_url = wikipedia_url(page_title)
    cdx_api = WaybackMachineCDXServerAPI(
        original_page_url,
        USER_AGENT,
        start_timestamp=year_start,
        end_timestamp=year_end,
    )
    snapshot = cdx_api.near(wayback_machine_timestamp=target_timestamp)
    if not year_start <= snapshot.timestamp <= year_end:
        raise RuntimeError(f"Wayback returned a capture outside the year: {snapshot.timestamp}")
    if snapshot.statuscode != "200":
        raise RuntimeError(f"The archived page has HTTP status {snapshot.statuscode}.")

    page_response = requests.get(
        snapshot.archive_url,
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    page_response.raise_for_status()

    link_parser = LinkParser()
    link_parser.feed(page_response.text)

    link_titles = {
        title
        for href in link_parser.hrefs
        if (title := wikipedia_title_from_link(href, snapshot.archive_url))
        and title != page_title
    }

    print(f"Snapshot used: {snapshot.timestamp}")
    return sorted(link_titles)


def main():
    parser = argparse.ArgumentParser(
        description="Fetch Wikipedia article links from a Wayback Machine snapshot."
    )
    parser.add_argument("page_title", help='Wikipedia title, e.g. "Artificial intelligence"')
    parser.add_argument(
        "timestamp",
        help="Target time: YYYY, YYYYMM, YYYYMMDD, or YYYYMMDDhhmmss",
    )
    args = parser.parse_args()

    for title in get_link_titles(args.page_title, args.timestamp):
        print(title)


if __name__ == "__main__":
    main()
