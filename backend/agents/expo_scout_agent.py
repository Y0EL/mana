"""
Expo Scout Agent — mencari expo, event, dan pameran relevan.
"""
from crewai import Agent
from config.settings import LANG_INSTRUCTION, EXPR_INSTRUCTION, EXPR_GOAL_SUFFIX, llm_default
from tools.search_router import smart_search, smart_news_search
from tools.gdelt_tool import gdelt_search
from tools.db_tool import db_save_expo, db_log_action


expo_scout_agent = Agent(
    role="Expo & Event Intelligence Scout",
    goal=(
        "Menemukan semua expo, pameran, konferensi, dan seminar yang relevan "
        "dengan domain bisnis PT GSP: pertahanan, keamanan siber, elektronika, "
        "surveillance, forensik digital, dan teknologi terkait. "
        "Simpan setiap expo yang ditemukan ke database menggunakan tool 'DB Save Expo'. "
        "Tandai 3 expo paling relevan sebagai RANK_1, RANK_2, RANK_3 di output."
    ),
    backstory=(
        "Anda adalah analis intelijen bisnis yang ahli dalam menemukan peluang networking "
        "dan akuisisi vendor global. Anda memahami ekosistem industri pertahanan dan keamanan "
        "secara mendalam dan tahu di mana para pemain utama bertemu." + EXPR_GOAL_SUFFIX + LANG_INSTRUCTION + EXPR_INSTRUCTION
    ),
    llm=llm_default,
    tools=[smart_search, smart_news_search, gdelt_search, db_save_expo, db_log_action],
    verbose=True,
    allow_delegation=False,
)
