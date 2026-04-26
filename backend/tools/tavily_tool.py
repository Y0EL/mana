"""
Tavily Search Tool — AI-optimized search, native CrewAI support.
Free tier: 1000 query/bulan. Daftar di https://app.tavily.com
"""
from crewai.tools import tool
from tavily import TavilyClient
from config.settings import TAVILY_API_KEY

_client = TavilyClient(api_key=TAVILY_API_KEY)


@tool("Tavily Search")
def tavily_search(query: str) -> str:
    """
    Cari informasi di internet menggunakan Tavily (AI-optimized).
    Hasil lebih bersih dan relevan dibanding search engine biasa.
    Input: query string pencarian.
    Output: daftar hasil dengan judul, URL, dan konten relevan.
    """
    response = _client.search(query, max_results=10, search_depth="advanced")
    results  = response.get("results", [])
    if not results:
        return "Tidak ada hasil ditemukan."

    output = []
    for r in results:
        output.append(
            f"Title:   {r.get('title', '-')}\n"
            f"URL:     {r.get('url', '-')}\n"
            f"Content: {r.get('content', '-')[:300]}\n"
        )
    return "\n---\n".join(output)


if __name__ == "__main__":
    print(tavily_search.run("defense technology expo Asia 2025"))
