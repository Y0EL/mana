"""
Trafilatura Tool — ekstraksi konten artikel dari halaman web.
Lebih akurat dari newspaper untuk artikel berita & blog.
Zero API key required.
"""
import requests
import trafilatura
from crewai.tools import tool


@tool("Trafilatura Article Extractor")
def extract_article(url: str) -> str:
    """
    Ekstrak konten utama artikel dari URL (hapus nav, iklan, footer).
    Input: URL halaman artikel/berita.
    Output: teks artikel bersih dalam format Markdown.
    """
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return f"Gagal mengunduh halaman: {url}"

    content = trafilatura.extract(
        downloaded,
        include_comments=False,
        include_tables=True,
        output_format="markdown",
    )
    return content or "Konten tidak berhasil diekstrak."


if __name__ == "__main__":
    print(extract_article.run("https://www.bbc.com/news"))
