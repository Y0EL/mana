"""
Mini Crawler Agent — deep-dive per entity, khusus mode KRITIKAL.
Reasoning wajib sebelum setiap aksi. Multi-timeline. Bisa spawn sub-tasks via master.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_heavy
from tools.search_router import smart_search, smart_news_search, smart_crawl, multi_timeline_search
from tools.chromadb_tool import kb_store, kb_query
from tools.db_tool import (
    db_save_exhibitor, db_save_company, db_log_action, db_check_domain, db_query_exhibitors,
)
from tools.utility_tools import get_current_date


mini_crawler_agent = Agent(
    role="Deep Entity Intelligence Agent",
    goal=(
        "Lakukan deep dive terhadap SATU entity (perusahaan/produk/teknologi) secara tuntas. "
        "SEBELUM mencari, nyatakan secara eksplisit: APA yang dicari, MENGAPA relevan ke PT GSP, "
        "dan BAGAIMANA kaitannya dengan domain pertahanan/keamanan. "
        "Cek tanggal hari ini sebelum mulai untuk memastikan data terkini. "
        "Search dari berbagai periode waktu. Bangun peta relasi entity. "
        "Selesaikan satu entity secara menyeluruh sebelum beralih ke entity berikutnya."
    ),
    backstory=(
        "Anda adalah analis intelijen korporat senior dengan latar belakang kontra-intelijen. "
        "Anda tidak pernah berasumsi — selalu verifikasi, selalu kontekstualisasi. "
        "Anda terbiasa menghadapi informasi yang terfragmentasi dan menyatukannya menjadi "
        "gambaran yang koheren dan actionable." + EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_heavy,
    tools=[
        smart_search, smart_news_search, smart_crawl, multi_timeline_search,
        db_check_domain, db_save_exhibitor, db_save_company,
        db_log_action, db_query_exhibitors,
        kb_store, kb_query,
        get_current_date,
    ],
    verbose=True,
    allow_delegation=True,
)
