"""
Jina Reader Tool — konversi halaman web ke Markdown bersih untuk LLM.
Zero API key: gunakan endpoint publik r.jina.ai
"""
import requests
from crewai.tools import tool


@tool("Jina Web Reader")
def jina_reader(url: str) -> str:
    """
    Ambil konten halaman web dan konversi ke Markdown bersih.
    Input: URL halaman web.
    Output: konten halaman dalam format Markdown, siap untuk diproses LLM.
    """
    response = requests.get(
        f"https://r.jina.ai/{url}",
        headers={"Accept": "text/plain"},
        timeout=30,
    )
    response.raise_for_status()
    return response.text[:10000]  # limit 10k karakter per halaman


if __name__ == "__main__":
    print(jina_reader.run("https://example.com"))
