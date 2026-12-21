"""Scrapy candidate collector, adapted from the job-scraper SitemapSpiders.

Run with: python -m scrapy runspider scripts/news_spider.py -a urls_file=urls.txt -O candidates.json
Each line in urls.txt is an article URL or a sitemap URL. Output needs editorial review.
"""

import re
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import scrapy
from scrapy.spiders import SitemapSpider


GEORGIAN = re.compile(r"\b(?:gruzin\w*|gruzj\w*|gruzińsk\w*|gruzinsk\w*)\b", re.I)


def clean(value):
    return " ".join((value or "").split())


def date_hint(text, published):
    """Only suggest an unambiguous relative date; an editor must verify context."""
    if not published or not re.search(r"\bwczoraj\b", text, re.I):
        return None
    try:
        return (date.fromisoformat(published) - timedelta(days=1)).isoformat()
    except ValueError:
        return None


def publication_date(value):
    value = clean(value)
    for candidate, pattern in ((value[:10], "%Y-%m-%d"), (value[:10], "%d.%m.%Y")):
        try:
            return datetime.strptime(candidate, pattern).date().isoformat()
        except ValueError:
            pass
    return None


class NewsSpider(SitemapSpider):
    name = "georgian_news"
    sitemap_rules = [(r"^https?://", "parse_article")]
    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "RETRY_TIMES": 3,
        "FEED_EXPORT_ENCODING": "utf-8",
    }

    def __init__(self, urls_file=None, mode="articles", failures_file=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.failures_file = failures_file
        if not urls_file:
            raise ValueError("Pass -a urls_file=PATH with article or sitemap URLs")
        if mode == "retry":
            self.failed_requests = [json.loads(line) for line in Path(urls_file).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
            self.seed_urls = [item["url"] for item in self.failed_requests]
        elif mode == "refresh":
            self.items = json.loads(Path(urls_file).read_text(encoding="utf-8-sig"))
            self.seed_urls = [item["sourceUrl"] for item in self.items]
        else:
            self.seed_urls = [line.strip() for line in Path(urls_file).read_text(encoding="utf-8-sig").splitlines()
                              if line.strip() and not line.lstrip().startswith("#")]
        if not self.seed_urls or any(urlparse(url).scheme not in ("http", "https") or not urlparse(url).netloc for url in self.seed_urls):
            raise ValueError("Seed file must contain valid HTTP(S) URLs")
        if mode not in ("articles", "archive", "media", "refresh", "retry"):
            raise ValueError("mode must be articles, archive, media, refresh or retry")
        self.mode = mode

    async def start(self):
        if self.mode == "retry":
            for item in self.failed_requests:
                kind = item.get("kind")
                if kind not in ("archive", "article"):
                    raise ValueError("Retry records must identify archive or article requests")
                meta = {"archive_url": item.get("archive_url", item["url"]), "archive_mode": item.get("archive_mode", "archive")} if kind == "archive" else {"archive_publication_date": item.get("archive_publication_date")}
                callback = self.parse_media_archive if kind == "archive" and meta["archive_mode"] == "media" else self.parse_archive if kind == "archive" else self.parse_article
                yield scrapy.Request(item["url"], callback=callback,
                                     errback=self.record_failure, meta=meta)
            return
        if self.mode == "refresh":
            for item in self.items:
                yield scrapy.Request(item["sourceUrl"], callback=self.refresh_metadata, cb_kwargs={"item": item})
            return
        for url in self.seed_urls:
            if self.mode in ("archive", "media"):
                callback = self.parse_media_archive if self.mode == "media" else self.parse_archive
                yield scrapy.Request(url, callback=callback, errback=self.record_failure, meta={"archive_url": url, "archive_mode": self.mode})
            elif urlparse(url).path.lower().endswith((".xml", ".xml.gz")):
                yield scrapy.Request(url, callback=self._parse_sitemap)
            else:
                yield scrapy.Request(url, callback=self.parse_article, errback=self.record_failure)

    def parse_archive(self, response):
        archive = urlparse(response.meta["archive_url"])
        for link in response.css("a[href]"):
            url = response.urljoin(link.attrib["href"])
            parsed = urlparse(url)
            same_host = parsed.hostname == archive.hostname
            police_host = lambda host: bool(host and (host in ("policja.pl", "www.policja.pl") or host.endswith(".policja.gov.pl")))
            same_police_network = police_host(archive.hostname) and police_host(parsed.hostname)
            query = parse_qs(parsed.query)
            archive_query = parse_qs(archive.query)
            same_period = all(query.get(key) == value for key, value in archive_query.items()
                              if key not in ("page", "archiwum"))
            if same_host and parsed.path == archive.path and query.get("page", [""])[0].isdigit() and same_period:
                yield response.follow(url, callback=self.parse_archive, errback=self.record_failure, meta={"archive_url": response.meta["archive_url"]})
            elif (same_host or same_police_network) and re.search(r"/\d+,[^/]+\.html$", parsed.path):
                container = link.xpath("ancestor::li[1] | ancestor::article[1]")
                entry = container or link.xpath("..")
                context = clean(" ".join(entry.xpath(".//text()").getall()))
                if GEORGIAN.search(context + " " + parsed.path):
                    match = re.search(r"\b(?:Dodano|Data publikacji)\s*:?\s*(\d{2}\.\d{2}\.\d{4})\b", context, re.I)
                    dates = {publication_date(value) for value in entry.css("time::attr(datetime)").getall()}
                    dates.discard(None)
                    archive_date = next(iter(dates)) if len(dates) == 1 else None
                    if not archive_date and not dates and match:
                        archive_date = publication_date(match.group(1))
                    yield response.follow(url, callback=self.parse_article, errback=self.record_failure, meta={"archive_publication_date": archive_date})

    def parse_media_archive(self, response):
        """Follow matching article links on the seed's own media site only."""
        host = urlparse(response.url).hostname
        for link in response.css("a[href]"):
            url = response.urljoin(link.attrib["href"])
            parsed = urlparse(url)
            path = parsed.path.rstrip("/")
            label = clean(" ".join(link.xpath(".//text() | .//img/@alt").getall()))
            if (parsed.scheme in ("http", "https") and parsed.hostname == host
                    and path != urlparse(response.url).path.rstrip("/")
                    and not re.search(r"/(?:tag|tagi|temat|autor|author|search|szukaj)(?:/|$)", path, re.I)
                    and GEORGIAN.search(label) and len(path) >= 25):
                yield response.follow(url, callback=self.parse_article, errback=self.record_failure)

    def record_failure(self, failure):
        request = failure.request
        record = {"url": request.url, "kind": "archive" if "archive_url" in request.meta else "article",
                  "error": failure.getErrorMessage()}
        for key in ("archive_url", "archive_mode", "archive_publication_date"):
            if key in request.meta:
                record[key] = request.meta[key]
        if self.failures_file:
            with Path(self.failures_file).open("a", encoding="utf-8") as output:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.logger.error("Failed %s request %s: %s", record["kind"], request.url, record["error"])

    def parse_article(self, response):
        title = clean(response.css('meta[property="og:title"]::attr(content)').get() or response.css("h1::text").get())
        selectors = ["article", ".article-content", ".articleContent", ".article-body", "#article", "main"]
        root = None
        for selector in selectors:
            matches = [node for node in response.css(selector)
                       if GEORGIAN.search(" ".join(node.xpath(".//text()").getall()))]
            if matches:
                root = max(matches, key=lambda node: len(" ".join(node.css("p").xpath(".//text()").getall())))
                break
        if root is None:
            self.logger.warning("No recognizable article body: %s", response.url)
            return
        paragraphs = [clean(" ".join(p.xpath(".//text()[not(ancestor::script) and not(ancestor::style)]").getall()))
                      for p in root.css("h3, p")]
        paragraphs = [p for p in paragraphs if p]
        if not paragraphs or not GEORGIAN.search(title + " " + " ".join(paragraphs)):
            return
        raw_date = (response.css('meta[property="article:published_time"]::attr(content)').get()
                    or response.css('meta[name="date"]::attr(content)').get()
                    or response.css('time::attr(datetime)').get()
                    or response.css('.data::text, .date::text, .publication-date::text').get() or "")
        published = publication_date(raw_date)
        date_candidates = []
        for value in response.css('[class*="date"]::text, [class*="Date"]::text, [itemprop="datePublished"]::text').getall():
            date_candidates.extend(re.findall(r"\b\d{2}\.\d{2}\.\d{4}\b", value))
        date_candidates = list(dict.fromkeys(value for value in date_candidates if publication_date(value)))
        if not published and len(date_candidates) == 1:
            published = publication_date(date_candidates[0])
        if not published:
            published = response.meta.get("archive_publication_date") if response.request else None
        image = response.css('meta[property="og:image"]::attr(content)').get()
        yield {
            "sourceUrl": response.url,
            "title": title,
            "publicationDate": published,
            "publicationDateCandidates": date_candidates,
            "eventDateHint": date_hint(" ".join(paragraphs), published),
            "imageUrl": response.urljoin(image) if image else None,
            "paragraphs": paragraphs,
        }

    def refresh_metadata(self, response, item):
        raw = (response.css('meta[property="article:published_time"]::attr(content)').get()
               or response.css('meta[name="date"]::attr(content)').get()
               or response.css('time::attr(datetime)').get()
               or response.css('.data::text, .date::text, .publication-date::text').get() or "")
        item["publicationDate"] = publication_date(raw)
        item["eventDateHint"] = date_hint(" ".join(item.get("paragraphs", [])), item["publicationDate"])
        yield item
