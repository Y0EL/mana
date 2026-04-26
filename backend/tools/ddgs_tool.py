"""
DuckDuckGo Search Tool — zero API key required.
Gunakan sebagai fallback atau primary search engine.
"""
from crewai.tools import tool
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS


@tool("DuckDuckGo Search")
def ddgs_search(query: str) -> str:
    """
    Cari informasi di internet menggunakan DuckDuckGo.
    Input: query string pencarian.
    Output: daftar hasil pencarian dengan judul, URL, dan snippet.
    """
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=10):
            results.append(f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}\n")
    return "\n---\n".join(results) if results else "Tidak ada hasil ditemukan."


if __name__ == "__main__":
    print(ddgs_search.run("cyber security expo Indonesia 2025"))
