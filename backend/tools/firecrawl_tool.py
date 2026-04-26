"""
Firecrawl Tool — LLM-ready web crawler.
Output langsung Markdown, handle JS-heavy sites.
Free tier: daftar di https://firecrawl.dev
"""
from crewai.tools import tool
from firecrawl import FirecrawlApp
from config.settings import FIRECRAWL_API_KEY

_app = FirecrawlApp(api_key=FIRECRAWL_API_KEY)


@tool("Firecrawl Scrape")
def firecrawl_scrape(url: str) -> str:
    """
    Scrape halaman web tunggal dan return konten sebagai Markdown bersih.
    Handle JavaScript-rendered pages dan anti-bot dasar.
    Input: URL halaman.
    Output: konten halaman dalam Markdown.
    """
    result = _app.scrape(url, formats=["markdown"])
    return result.markdown or "Konten tidak berhasil di-scrape."


@tool("Firecrawl Crawl Site")
def firecrawl_crawl(url: str, max_pages: int = 10) -> str:
    """
    Crawl seluruh website mulai dari URL dan kumpulkan semua halaman.
    Berguna untuk memetakan semua produk/solusi dari website vendor.
    Input: URL awal website, max_pages (default 10).
    Output: konten semua halaman yang di-crawl dalam Markdown.
    """
    result = _app.crawl(
        url,
        limit=max_pages,
        scrape_options={"formats": ["markdown"]},
    )
    pages = result.data if hasattr(result, "data") else []
    if not pages:
        return "Tidak ada halaman berhasil di-crawl."

    output = []
    for page in pages:
        url_str = getattr(page, "url", "-")
        md_str  = getattr(page, "markdown", "") or ""
        output.append(f"URL: {url_str}\n\n{md_str[:2000]}")
    return "\n\n===\n\n".join(output)


if __name__ == "__main__":
    print(firecrawl_scrape.run("https://example.com"))
