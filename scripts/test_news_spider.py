import unittest
import asyncio
import json
from unittest.mock import mock_open, patch

from scrapy.http import HtmlResponse, Request
from news_spider import NewsSpider, date_hint, publication_date


class NewsSpiderTests(unittest.TestCase):
    def test_extracts_candidate_and_relative_date(self):
        spider = NewsSpider.__new__(NewsSpider)
        url = "https://news.test/article"
        html = '''<html><head><meta property="og:title" content="Gruzin w Polsce">
          <meta property="article:published_time" content="2024-03-01T10:00:00+01:00">
          <meta property="og:image" content="/image.jpg"></head>
          <body><article><p>Wczoraj zatrzymano obywatela Gruzji.</p></article></body></html>'''
        response = HtmlResponse(url, body=html.encode("utf-8"), encoding="utf-8", request=Request(url))
        item = list(spider.parse_article(response))[0]
        self.assertEqual(item["eventDateHint"], "2024-02-29")
        self.assertEqual(item["imageUrl"], "https://news.test/image.jpg")
        self.assertEqual(item["sourceUrl"], url)

    def test_dates_require_publication_and_relative_marker(self):
        self.assertIsNone(date_hint("Wczoraj", None))
        self.assertIsNone(date_hint("Zdarzenie", "2024-01-01"))
        self.assertEqual(publication_date("23.02.2024"), "2024-02-23")
        self.assertIsNone(publication_date("31.02.2024"))

    def test_extracts_publication_date_from_border_guard_markup(self):
        spider = NewsSpider.__new__(NewsSpider)
        html = '<div class="data icon-info">08.03.2024</div><article><p>Wczoraj zatrzymano Gruzina.</p></article>'
        response = HtmlResponse("https://news.test/article", body=html.encode("utf-8"), encoding="utf-8")
        item = list(spider.parse_article(response))[0]
        self.assertEqual(item["publicationDate"], "2024-03-08")
        self.assertEqual(item["eventDateHint"], "2024-03-07")

    def test_selects_relevant_article_when_related_story_comes_first(self):
        spider = NewsSpider.__new__(NewsSpider)
        html = '<article><p>Inna wiadomość.</p></article><article><p>Gruzin został zatrzymany.</p></article>'
        response = HtmlResponse("https://news.test/article", body=html.encode("utf-8"), encoding="utf-8")
        self.assertIn("Gruzin", list(spider.parse_article(response))[0]["paragraphs"][0])

    def test_unrelated_article_is_skipped(self):
        spider = NewsSpider.__new__(NewsSpider)
        response = HtmlResponse("https://news.test/article", body=b"<article><p>Inna wiadomosc</p></article>", encoding="utf-8")
        self.assertEqual(list(spider.parse_article(response)), [])

    def test_archive_follows_matching_articles_and_pagination(self):
        spider = NewsSpider.__new__(NewsSpider)
        url = "https://news.test/ko/aktualnosci"
        html = b'''<div><div><a href="/ko/aktualnosci/42,relacja.html">Gruzin zatrzymany</a></div></div>
                   <a href="?page=2">2</a><a href="https://other.test/ko/aktualnosci/43,x.html">Gruzin</a>'''
        request = Request(url, meta={"archive_url": url})
        response = HtmlResponse(url, body=html, encoding="utf-8", request=request)
        requests = list(spider.parse_archive(response))
        self.assertEqual({request.url for request in requests}, {url + "?page=2", url + "/42,relacja.html"})

    def test_police_archive_stays_in_requested_period(self):
        spider = NewsSpider.__new__(NewsSpider)
        url = "https://police.test/wiadomosci?m=7&y=2023"
        html = b'''<li>Obywatel Gruzji zatrzymany <a href="/pom/informacje/wiadomosci/123,relacja.html">Wiadomosc</a></li>
                   <a href="?m=7&amp;y=2023&amp;page=2">2</a>
                   <a href="?m=8&amp;y=2023&amp;page=2">Inny miesiac</a>'''
        response = HtmlResponse(url, body=html, encoding="utf-8", request=Request(url, meta={"archive_url": url}))
        requests = list(spider.parse_archive(response))
        self.assertEqual({request.url for request in requests}, {
            "https://police.test/pom/informacje/wiadomosci/123,relacja.html",
            "https://police.test/wiadomosci?m=7&y=2023&page=2",
        })

    def test_archive_publication_date_is_carried_to_article(self):
        spider = NewsSpider.__new__(NewsSpider)
        archive_url = "https://police.test/wiadomosci?m=7&y=2023"
        html = b'<li><a href="/pol/aktualnosci/123,relacja.html">Gruzin zatrzymany. Dodano: 26.07.2023</a></li>'
        archive = HtmlResponse(archive_url, body=html, encoding="utf-8", request=Request(archive_url, meta={"archive_url": archive_url}))
        article_request = list(spider.parse_archive(archive))[0]
        article = HtmlResponse(article_request.url, body=b'<article><p>Wczoraj zatrzymano Gruzina.</p></article>', encoding="utf-8", request=article_request)
        item = list(spider.parse_article(article))[0]
        self.assertEqual(item["publicationDate"], "2023-07-26")
        self.assertEqual(item["eventDateHint"], "2023-07-25")

    def test_police_archive_time_element_is_used(self):
        spider = NewsSpider.__new__(NewsSpider)
        url = "https://police.test/wiadomosci?m=7&y=2023"
        html = b'<li class="nnews"><a href="/pol/aktualnosci/123,relacja.html"><h3>Gruzin</h3><time class="data" datetime="2023-07-26">26.07.2023</time></a></li>'
        response = HtmlResponse(url, body=html, encoding="utf-8", request=Request(url, meta={"archive_url": url}))
        request = list(spider.parse_archive(response))[0]
        self.assertEqual(request.meta["archive_publication_date"], "2023-07-26")

    def test_police_archive_follows_local_police_subdomains_only(self):
        spider = NewsSpider.__new__(NewsSpider)
        url = "https://regionalna.policja.gov.pl/aktualnosci?m=7&y=2023"
        html = b'''<li><a href="https://miasto.policja.gov.pl/aktualnosci/123,relacja.html">Gruzin</a></li>
                   <li><a href="https://policja.gov.pl.example.test/123,relacja.html">Gruzin</a></li>
                   <a href="https://miasto.policja.gov.pl/aktualnosci?m=7&amp;y=2023&amp;page=2">2</a>'''
        response = HtmlResponse(url, body=html, encoding="utf-8", request=Request(url, meta={"archive_url": url}))
        requests = list(spider.parse_archive(response))
        self.assertEqual([r.url for r in requests], ["https://miasto.policja.gov.pl/aktualnosci/123,relacja.html"])

    def test_failed_archive_retains_period_for_retry(self):
        spider = NewsSpider.__new__(NewsSpider)
        spider.failures_file = "scraper-failures-test.jsonl"
        url = "https://policja.pl/wiadomosci?m=7&y=2023&page=2"
        archive_url = "https://policja.pl/wiadomosci?m=7&y=2023"
        failure = type("Failure", (), {"request": Request(url, meta={"archive_url": archive_url}),
                                       "getErrorMessage": lambda self: "connection failed"})()
        output = mock_open()
        with patch("pathlib.Path.open", output):
            spider.record_failure(failure)
        record = json.loads(output().write.call_args.args[0])
        self.assertEqual(record["archive_url"], archive_url)
        self.assertEqual(record["kind"], "archive")
        with patch("pathlib.Path.read_text", return_value=json.dumps(record)):
            retry_spider = NewsSpider(urls_file="unused", mode="retry")
        async def collect():
            return [request async for request in retry_spider.start()]
        request = asyncio.run(collect())[0]
        self.assertEqual(request.url, url)
        self.assertEqual(request.meta["archive_url"], archive_url)
        self.assertEqual(request.callback.__name__, "parse_archive")

    def test_media_archive_follows_only_relevant_article_links_on_same_site(self):
        spider = NewsSpider.__new__(NewsSpider)
        url = "https://news.test/tag/gruzin"
        html = b'''<a href="/wiadomosci/gruzin-zatrzymany-w-miescie-123">Gruzin zatrzymany</a>
                   <a href="/wiadomosci/inne-wydarzenie-123456789">Inne wydarzenie</a>
                   <a href="/tag/gruzini-w-polsce-123456">Gruzin temat</a>
                   <a href="https://other.test/wiadomosci/gruzin-zatrzymany-123">Gruzin</a>'''
        response = HtmlResponse(url, body=html, encoding="utf-8", request=Request(url, meta={"archive_url": url}))
        requests = list(spider.parse_media_archive(response))
        self.assertEqual([r.url for r in requests], ["https://news.test/wiadomosci/gruzin-zatrzymany-w-miescie-123"])

    def test_retry_media_archive_preserves_callback(self):
        record = {"url": "https://news.test/tag/gruzin", "kind": "archive", "archive_mode": "media"}
        with patch("pathlib.Path.read_text", return_value=json.dumps(record)):
            spider = NewsSpider(urls_file="unused", mode="retry")
        async def collect():
            return [request async for request in spider.start()]
        self.assertEqual(asyncio.run(collect())[0].callback.__name__, "parse_media_archive")

    def test_retry_article_preserves_archive_publication_date(self):
        record = {"url": "https://policja.pl/123,article.html", "kind": "article", "archive_publication_date": "2023-07-26"}
        with patch("pathlib.Path.read_text", return_value=json.dumps(record)):
            spider = NewsSpider(urls_file="unused", mode="retry")
        async def collect():
            return [request async for request in spider.start()]
        request = asyncio.run(collect())[0]
        self.assertEqual(request.meta["archive_publication_date"], "2023-07-26")
        self.assertEqual(request.callback.__name__, "parse_article")


if __name__ == "__main__":
    unittest.main()
