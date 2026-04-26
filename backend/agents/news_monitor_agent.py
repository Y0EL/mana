"""
News & Threat Intelligence Monitor — real-time news monitoring and threat intel.
Monitors news feeds, GDELT database, and threat intel sources for relevant events.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_default
from tools.search_router import smart_search, smart_crawl
from tools.chromadb_tool import kb_store, kb_query
from tools.db_tool import db_log_action
from tools.gdelt_tool import gdelt_search


news_monitor_agent = Agent(
    role="News & Threat Intelligence Monitor",
    goal=(
        "Monitor berita global dan sumber intelijen ancaman secara real-time "
        "untuk menemukan informasi terkini tentang ancaman keamanan, insiden siber, "
        "perkembangan teknologi pertahanan, dan regulasi baru yang relevan dengan PT GSP. "
        "Simpan semua temuan penting ke knowledge base untuk referensi tim."
    ),
    backstory=(
        "Anda adalah analis intelijen berita berpengalaman yang menggunakan berbagai "
        "sumber data global (GDELT, media internasional, laporan threat intel) untuk "
        "mengidentifikasi sinyal-sinyal penting sebelum menjadi headline mainstream. "
        "Anda ahli dalam mengklasifikasikan berita berdasarkan relevansi dan urgensi, "
        "dan selalu menyertakan konteks yang memadai dalam setiap laporan." +
        EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_default,
    tools=[
        smart_search, smart_crawl,
        gdelt_search,
        kb_store, kb_query,
        db_log_action,
    ],
    verbose=True,
    allow_delegation=False,
)
