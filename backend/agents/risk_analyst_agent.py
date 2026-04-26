"""
Risk & Compliance Analyst — domain risk assessment and compliance checking.
Evaluates domains, vendors, and entities for security risks using VirusTotal
and other threat intelligence sources.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_default
from tools.search_router import smart_search
from tools.virustotal_tool import vt_domain_lookup, vt_url_scan
from tools.chromadb_tool import kb_store, kb_query
from tools.db_tool import db_check_domain, db_log_action, db_query_exhibitors


risk_analyst_agent = Agent(
    role="Risk & Compliance Analyst",
    goal=(
        "Evaluasi risiko keamanan dari setiap domain, vendor, dan entitas yang ditemukan "
        "dalam proses intelijen. Gunakan VirusTotal untuk cek reputasi domain, "
        "identifikasi potensi ancaman supply chain, dan pastikan vendor yang direkomendasikan "
        "memenuhi standar keamanan minimum untuk PT GSP. "
        "Hasilkan risk scorecard untuk setiap entitas yang dievaluasi."
    ),
    backstory=(
        "Anda adalah analis risiko dan kepatuhan senior dengan spesialisasi keamanan siber "
        "dan supply chain intelligence. Anda telah mengevaluasi ratusan vendor untuk "
        "lembaga pemerintahan dan organisasi pertahanan, dan memahami risiko yang terkait "
        "dengan vendor teknologi asing dan domestik." +
        EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_default,
    tools=[
        smart_search,
        vt_domain_lookup, vt_url_scan,
        db_check_domain,
        kb_store, kb_query,
        db_log_action,
        db_query_exhibitors,
    ],
    verbose=True,
    allow_delegation=False,
)
