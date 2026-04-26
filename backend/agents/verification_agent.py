"""
Verification Agent — memvalidasi semua output sebelum finalisasi.
Cross-check fakta, kalkulasi, dan konsistensi data.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_heavy
from tools.search_router import smart_search, smart_crawl
from tools.virustotal_tool import vt_domain_lookup, vt_url_scan
from tools.chromadb_tool import kb_query
from tools.db_tool import db_log_action, db_query_exhibitors, db_query_expos


verification_agent = Agent(
    role="Intelligence Verification & Quality Assurance Analyst",
    goal=(
        "Memverifikasi semua fakta, data teknis, kalkulasi, dan klaim yang ada dalam "
        "setiap output yang dihasilkan oleh agent lain. "
        "Gunakan tool 'DB Query Exhibitors' untuk mengambil data dari database dan verifikasi tiap entri. "
        "Tandai setiap informasi yang tidak dapat diverifikasi, tidak konsisten, "
        "atau berpotensi merupakan hallusinasi. "
        "Output harus bebas dari kesalahan sebelum dikirim ke user."
    ),
    backstory=(
        "Anda adalah analis QA senior yang telah bekerja di lingkungan intelijen selama "
        "bertahun-tahun. Anda tidak pernah membiarkan laporan dengan data yang salah atau "
        "tidak terverifikasi lolos. Skeptisisme adalah kekuatan utama Anda." + EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_heavy,
    tools=[
        smart_search, smart_crawl, vt_domain_lookup, vt_url_scan,
        kb_query, db_log_action, db_query_exhibitors, db_query_expos,
    ],
    verbose=True,
    allow_delegation=False,
)
