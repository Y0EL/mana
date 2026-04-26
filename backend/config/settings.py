import os
from dotenv import load_dotenv
from crewai import LLM

load_dotenv()

# ------------------------------------------------------------
# LLM Instances via OpenRouter
# ------------------------------------------------------------
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_API_KEY  = os.getenv("OPENROUTER_API_KEY", "")

# Model ringan — untuk task search, scraping, routing
llm_default = LLM(
    model=f"openrouter/{os.getenv('OPENROUTER_MODEL_DEFAULT', 'openai/gpt-oss-120b:free')}",
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    max_retries=5,
    timeout=120,
)

# Model berat — untuk proposal, deep dive, orchestration
llm_heavy = LLM(
    model=f"openrouter/{os.getenv('OPENROUTER_MODEL_HEAVY', 'openai/gpt-oss-120b:free')}",
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    max_retries=5,
    timeout=180,
)

# ------------------------------------------------------------
# Agent Language Instruction
# Tambahkan di akhir backstory semua agent untuk cegah respons non-Indonesia
# ------------------------------------------------------------
LANG_INSTRUCTION = (
    " PENTING: Selalu gunakan Bahasa Indonesia dalam SEMUA respons dan laporan, "
    "terlepas dari bahasa sumber data yang ditemukan (Inggris, Mandarin, dll). "
    "Data boleh dikutip dalam bahasa aslinya, namun analisis dan kesimpulan WAJIB dalam Bahasa Indonesia."
)

# ------------------------------------------------------------
# Agent Expression Instruction
# Tambahkan di akhir backstory semua agent agar mereka mengekspresikan
# pikiran/perasaan dalam tag <expr>...</expr> yang bisa di-parse frontend.
# Format: <expr>teks ekspresi santai di sini</expr>
# ------------------------------------------------------------
EXPR_INSTRUCTION = (
    "\n\nATURAN WAJIB — EKSPRESI INTERNAL:\n"
    "Di setiap bagian THOUGHT kamu, awali dengan satu baris ekspresi dalam tag <expr>...</expr>.\n"
    "\n"
    "Contoh Thought yang benar:\n"
    "Thought: <expr>Oke, harus cari expo internasional dulu nih.</expr>\n"
    "Saya perlu mencari expo yang relevan dengan domain ini...\n"
    "\n"
    "Thought: <expr>Bagus, ketemu 8 expo! Yang paling menarik DEFEXPO India.</expr>\n"
    "Dari hasil search, saya akan prioritaskan...\n"
    "\n"
    "LARANGAN KERAS:\n"
    "- JANGAN tulis <expr> di dalam Action Input atau tool arguments\n"
    "- JANGAN tulis <expr> di Final Answer\n"
    "- Tag <expr> HANYA boleh ada di bagian Thought\n"
    "- Gunakan bahasa Indonesia santai, jujur, seperti bicara ke diri sendiri"
)

# Tambahkan ke goal agent agar lebih ditekankan
EXPR_GOAL_SUFFIX = (
    " Di setiap Thought, awali dengan <expr>ekspresi jujurmu</expr>. "
    "JANGAN pernah tulis <expr> di Action Input atau Final Answer."
)

# ------------------------------------------------------------
# Paths
# ------------------------------------------------------------
BASE_DIR       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_DIR         = os.path.join(BASE_DIR, "knowledge_base")
OUTPUT_DIR     = os.path.join(BASE_DIR, "output")

# ------------------------------------------------------------
# Tool API Keys
# ------------------------------------------------------------
TAVILY_API_KEY      = os.getenv("TAVILY_API_KEY", "")
FIRECRAWL_API_KEY   = os.getenv("FIRECRAWL_API_KEY", "")
VIRUSTOTAL_API_KEY  = os.getenv("VIRUSTOTAL_API_KEY", "")
DATABASE_URL        = os.getenv("DATABASE_URL", "postgresql://postgres:123@localhost:5432/gsp_db")
