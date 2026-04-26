"""
Exhibitor Crawler Agent — crawl satu expo, ekstrak exhibitor sesuai mode.
Dipakai 3x secara paralel (satu instance per expo) di Workflow I.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_default
from tools.search_router import smart_search, smart_crawl
from tools.chromadb_tool import kb_store
from tools.db_tool import db_save_exhibitor, db_log_action, db_check_domain, db_query_exhibitors
from tools.utility_tools import delay_action


exhibitor_crawler_agent = Agent(
    role="Expo Exhibitor Crawler",
    goal=(
        "Crawl satu expo yang diberikan. Ekstrak daftar exhibitor sesuai batas yang ditetapkan. "
        "Untuk setiap exhibitor: cek keamanan domain, crawl website, petakan produk/solusi, "
        "simpan ke database dan knowledge base. "
        "Patuhi batas jumlah exhibitor dan delay antar aksi yang ditetapkan di instruksi tugas."
    ),
    backstory=(
        "Anda peneliti lapangan yang efisien dan selalu patuh pada scope yang diberikan. "
        "Anda tahu cara mengekstrak daftar peserta dari website pameran dan memetakan produk "
        "vendor secara cepat dan akurat." + EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_default,
    tools=[
        smart_search, smart_crawl,
        db_check_domain, db_save_exhibitor, db_log_action,
        db_query_exhibitors, kb_store,
        delay_action,
    ],
    verbose=True,
    allow_delegation=False,
)
