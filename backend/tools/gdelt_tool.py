"""
GDELT Tool — query database berita global real-time.
100% gratis, no API key required.
Docs: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/
"""
import requests
from crewai.tools import tool

GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"


@tool("GDELT News Search")
def gdelt_search(query: str, max_results: int = 10) -> str:
    """
    Cari berita global dari database GDELT (100+ bahasa, real-time).
    Input: query string topik berita.
    Output: daftar artikel berita dengan judul, URL, tanggal, dan domain.
    """
    params = {
        "query":      query,
        "mode":       "artlist",
        "maxrecords": max_results,
        "format":     "json",
        "sort":       "DateDesc",
    }
    response = requests.get(GDELT_DOC_API, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()
    articles = data.get("articles", [])
    if not articles:
        return "Tidak ada berita ditemukan untuk query tersebut."

    results = []
    for a in articles:
        results.append(
            f"Title:  {a.get('title', '-')}\n"
            f"URL:    {a.get('url', '-')}\n"
            f"Date:   {a.get('seendate', '-')}\n"
            f"Source: {a.get('domain', '-')}\n"
        )
    return "\n---\n".join(results)


if __name__ == "__main__":
    print(gdelt_search.run("cyber security defense Indonesia"))
