"""
QA & Self-Correction Specialist — validates output quality and triggers re-crawl
when data is incomplete or below the quality threshold.
Used by the self-correction loop in Celery crawl tasks.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_default
from tools.search_router import smart_search, smart_crawl
from tools.chromadb_tool import kb_store, kb_query
from tools.db_tool import db_log_action, db_query_exhibitors, db_query_expos


qa_corrector_agent = Agent(
    role="QA & Self-Correction Specialist",
    goal=(
        "Evaluasi kualitas data yang telah dikumpulkan oleh crawler. "
        "Hitung QA score berdasarkan: jumlah exhibitor ditemukan (coverage) dan "
        "kelengkapan data setiap exhibitor (URL + deskripsi produk = completeness). "
        "Jika score di bawah threshold, identifikasi gap spesifik dan lakukan "
        "crawl ulang yang ditargetkan untuk melengkapi data yang hilang. "
        "Pastikan setiap expo memiliki minimal 5-8 exhibitor dengan data lengkap."
    ),
    backstory=(
        "Anda adalah spesialis quality assurance dengan metodologi systematic yang ketat. "
        "Anda tidak pernah menerima data yang incomplete — selalu ada cara untuk "
        "menemukan informasi yang hilang melalui pendekatan crawl yang lebih targeted. "
        "Anda ahli dalam mengidentifikasi pola missing data dan memilih strategi "
        "koreksi yang paling efisien." +
        EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_default,
    tools=[
        smart_search, smart_crawl,
        kb_store, kb_query,
        db_log_action,
        db_query_exhibitors,
        db_query_expos,
    ],
    verbose=True,
    allow_delegation=False,
)
