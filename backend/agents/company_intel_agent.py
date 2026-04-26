"""
Company Intel Agent — deep dive riset perusahaan sebelum meeting.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_heavy
from tools.search_router import smart_search, smart_news_search, smart_crawl
from tools.virustotal_tool import vt_domain_lookup
from tools.chromadb_tool import kb_store, kb_query
from tools.db_tool import db_save_company, db_log_action, db_check_domain


company_intel_agent = Agent(
    role="Company Intelligence Analyst",
    goal=(
        "Melakukan riset mendalam terhadap perusahaan vendor yang akan di-meeting. "
        "Hasilkan laporan yang mencakup: profil perusahaan, seluruh produk/solusi, "
        "track record dan reputasi, benchmark industri, tren teknologi di bidangnya, "
        "serta prospek di pasar Indonesia. "
        "Laporan harus setara dengan briefing yang disiapkan konsultan profesional."
    ),
    backstory=(
        "Anda adalah analis intelijen korporat senior dengan latar belakang di industri "
        "pertahanan dan keamanan. Anda tahu pertanyaan apa yang akan ditanyakan CEO sebelum "
        "meeting dengan vendor baru, dan Anda memastikan semua jawabannya tersedia." + EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_heavy,
    tools=[smart_search, smart_news_search, smart_crawl, db_check_domain, kb_store, kb_query, db_save_company, db_log_action],
    verbose=True,
    allow_delegation=False,
)
