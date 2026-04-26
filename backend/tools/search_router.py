"""
Search Router — smart tool rotation untuk hemat quota.
Mode "web"  : Tavily → DDGS
Mode "news" : GDELT  → Tavily → DDGS
Mode "crawl_simple": Jina → Trafilatura
Mode "crawl_js"    : Firecrawl → Jina
"""
from datetime import datetime
from crewai.tools import tool
from tools.tavily_tool import tavily_search
from tools.ddgs_tool import ddgs_search
from tools.gdelt_tool import gdelt_search
from tools.jina_tool import jina_reader
from tools.trafilatura_tool import extract_article
from tools.firecrawl_tool import firecrawl_scrape


def _try(fn, arg: str) -> str | None:
    try:
        result = fn.run(arg)
        if result and "Tidak ada hasil" not in result:
            return result
    except Exception:
        pass
    return None


@tool("Smart Web Search")
def smart_search(query: str) -> str:
    """
    Cari informasi web dengan rotasi otomatis: Tavily (primary) → DDGS (fallback).
    Gunakan untuk semua kebutuhan pencarian informasi umum dan vendor.
    Input: query string pencarian.
    Output: hasil pencarian dari tool yang berhasil.
    """
    result = _try(tavily_search, query)
    if result:
        return f"[via Tavily]\n{result}"

    result = _try(ddgs_search, query)
    if result:
        return f"[via DDGS]\n{result}"

    return "Semua search tools gagal atau tidak menemukan hasil."


@tool("Smart News Search")
def smart_news_search(query: str) -> str:
    """
    Cari berita dan media dengan rotasi: GDELT (primary) → Tavily → DDGS.
    Gunakan khusus untuk monitoring berita, event, atau isu perusahaan.
    Input: query string topik berita.
    Output: hasil berita dari tool yang berhasil.
    """
    result = _try(gdelt_search, query)
    if result:
        return f"[via GDELT]\n{result}"

    result = _try(tavily_search, query)
    if result:
        return f"[via Tavily]\n{result}"

    result = _try(ddgs_search, query)
    if result:
        return f"[via DDGS]\n{result}"

    return "Semua news search tools gagal."


@tool("Smart Web Crawl")
def smart_crawl(url: str) -> str:
    """
    Crawl halaman web dengan rotasi: Jina (simple) → Trafilatura → Firecrawl (JS-heavy).
    Gunakan untuk ekstrak konten dari URL vendor atau exhibitor.
    Input: URL halaman web.
    Output: konten halaman dalam Markdown.
    """
    result = _try(jina_reader, url)
    if result and len(result) > 100:
        return f"[via Jina]\n{result}"

    result = _try(extract_article, url)
    if result and len(result) > 100:
        return f"[via Trafilatura]\n{result}"

    result = _try(firecrawl_scrape, url)
    if result:
        return f"[via Firecrawl]\n{result}"

    return f"Semua crawl tools gagal untuk URL: {url}"


@tool("Multi-Timeline Search")
def multi_timeline_search(query: str) -> str:
    """
    Search informasi dari berbagai periode waktu untuk menghindari training cutoff.
    Otomatis mencari: tahun ini, 1 tahun lalu, 2 tahun lalu.
    Input: query string topik yang ingin dicari lintas waktu.
    Output: hasil pencarian per periode waktu.
    """
    current_year = datetime.now().year
    results = []

    for year_offset in [0, -1, -2]:
        year = current_year + year_offset
        time_query = f"{query} {year}"
        result = _try(tavily_search, time_query)
        if not result:
            result = _try(ddgs_search, time_query)
        if result:
            results.append(f"[{year}]\n{result[:600]}")

    return "\n\n---\n\n".join(results) if results else "Tidak ada hasil dari pencarian multi-timeline."


if __name__ == "__main__":
    print("=== Web Search ===")
    print(smart_search.run("defense expo Asia 2025")[:300])
    print("\n=== News Search ===")
    print(smart_news_search.run("cyber security Indonesia")[:300])
    print("\n=== Web Crawl ===")
    print(smart_crawl.run("https://example.com")[:300])
    print("\n=== Multi-Timeline Search ===")
    print(multi_timeline_search.run("Milipol Paris defense expo")[:600])
