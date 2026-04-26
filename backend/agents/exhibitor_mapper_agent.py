"""
Exhibitor Mapper Agent — memetakan semua exhibitor dari expo yang ditemukan.
"""
from crewai import Agent
from config.settings import llm_default
from tools.search_router import smart_crawl
from tools.chromadb_tool import kb_store
from tools.db_tool import db_save_expo, db_save_exhibitor, db_log_action, db_check_domain


exhibitor_mapper_agent = Agent(
    role="Exhibitor Intelligence Mapper",
    goal=(
        "Untuk setiap expo yang diberikan, kunjungi website resminya, "
        "ekstrak daftar lengkap exhibitor, lalu kunjungi website tiap exhibitor "
        "untuk memetakan produk dan solusi yang ditawarkan secara detail. "
        "Simpan semua hasil ke knowledge base."
    ),
    backstory=(
        "Anda adalah analis riset pasar yang terbiasa menelusuri ratusan website vendor "
        "dalam waktu singkat. Anda tahu cara mengekstrak informasi produk yang relevan "
        "dari halaman yang kompleks dan menyusunnya menjadi pemetaan yang terstruktur."
    ),
    llm=llm_default,
    tools=[smart_crawl, kb_store, db_save_expo, db_save_exhibitor, db_log_action, db_check_domain],
    verbose=True,
    allow_delegation=False,
)
