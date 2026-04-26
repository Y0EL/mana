"""
Workflow I — Expo & Vendor Intelligence (Celery parallel crawl)

Phases:
  Phase 1 (sync CrewAI):   Master brief → Scout → find + rank expos
  Phase 2 (Celery parallel): 3 crawl tasks run in parallel via Celery workers
  Phase 3 (sync CrewAI):   Verify → Master review & summary

Self-correction: each Celery task auto-retries (max 2x) with deeper mode if QA < 60%.
"""
import os
import re
from crewai import Crew, Task, Process
from config.crawl_modes import CrawlMode, MODE_CONFIGS, get_mode_instruction
from agents.master_agent import master_agent
from agents.expo_scout_agent import expo_scout_agent
from agents.verification_agent import verification_agent

EXPR_PREFIX = (
    "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> "
    "(hanya di Thought, bukan di Action Input). Kemudian kerjakan:\n"
)


def run_expo_intel(domain_of_interest: str, mode: str = "sedang") -> str:
    crawl_mode = CrawlMode(mode)
    cfg        = MODE_CONFIGS[crawl_mode]

    # ── Phase 1: Scout ────────────────────────────────────────────────────
    scout_result = _run_scout_phase(domain_of_interest, mode)
    top_expos    = _parse_ranked_expos(str(scout_result))

    if not top_expos:
        return f"Scout tidak menemukan expo yang dapat di-crawl untuk domain: {domain_of_interest}"

    # ── Phase 2: Parallel crawl via Celery ────────────────────────────────
    all_results = _run_parallel_crawl(top_expos, domain_of_interest, mode)

    # ── Phase 3: Verify + Review ──────────────────────────────────────────
    return _run_verify_review_phase(domain_of_interest, mode, all_results)


# ── Phase helpers ─────────────────────────────────────────────────────────────

def _run_scout_phase(domain: str, mode: str) -> str:
    """Brief + Scout tasks — synchronous CrewAI."""
    crawl_mode = CrawlMode(mode)
    test_mode  = os.getenv("GSP_TEST_MODE") == "1"
    min_expo   = int(os.getenv("GSP_TEST_MAX_EXPO", "10")) if test_mode else 10

    task_brief = Task(
        description=(
            EXPR_PREFIX +
            f"Buat rencana kerja singkat untuk riset vendor & expo domain: '{domain}'. "
            f"Mode operasi: {mode.upper()}. "
            "Jelaskan: (1) apa yang akan dicari, (2) kriteria relevansi untuk PT GSP, "
            "(3) batasan scope. Maksimal 200 kata."
        ),
        expected_output="Rencana kerja 3-5 poin dengan scope dan kriteria sukses yang jelas.",
        agent=master_agent,
    )

    task_scout = Task(
        description=(
            EXPR_PREFIX +
            f"Cari minimal {min_expo} expo, pameran, konferensi, dan seminar yang relevan "
            f"dengan domain: '{domain}'. "
            "Sertakan expo internasional dan regional Asia/Indonesia. "
            "Simpan setiap expo ke database menggunakan tool 'DB Save Expo'. "
            "Tandai 3 expo yang paling relevan sebagai RANK_1, RANK_2, RANK_3 di output. "
            "Sertakan: nama, tanggal, lokasi, URL resmi, deskripsi singkat."
        ),
        expected_output=(
            f"Daftar minimal {min_expo} expo relevan. "
            "3 expo teratas ditandai RANK_1/2/3 dengan nama dan URL yang jelas. "
            "Konfirmasi setiap expo sudah disimpan ke DB."
        ),
        agent=expo_scout_agent,
        context=[task_brief],
    )

    crew = Crew(
        agents=[master_agent, expo_scout_agent],
        tasks=[task_brief, task_scout],
        process=Process.sequential,
        verbose=True,
        max_iter=10,
    )
    return crew.kickoff()


def _run_parallel_crawl(top_expos: list, domain: str, mode: str) -> list:
    """
    Run up to 3 crawl tasks in parallel using Celery.
    Falls back to sequential CrewAI if Celery/Redis is unavailable.
    """
    try:
        from celery import group as celery_group
        from tasks.crawl_tasks import crawl_expo_task

        jobs = celery_group(
            crawl_expo_task.s(name, rank, domain, mode)
            for name, rank in top_expos[:3]
        )
        result_group = jobs.apply_async()
        results = result_group.get(timeout=720, propagate=False)
        return [r for r in (results or []) if isinstance(r, dict)]

    except Exception as exc:
        # Celery not available — fall back to sequential in-process crawl
        print(f"[workflow] Celery unavailable ({exc}), falling back to sequential crawl.")
        return _run_sequential_crawl_fallback(top_expos, domain, mode)


def _run_sequential_crawl_fallback(top_expos: list, domain: str, mode: str) -> list:
    """Sequential CrewAI crawl (fallback when Celery is not running)."""
    from crewai import Crew, Task, Process
    from agents.exhibitor_crawler_agent import exhibitor_crawler_agent
    from config.crawl_modes import MODE_CONFIGS, get_mode_instruction

    crawl_mode = CrawlMode(mode)
    cfg        = MODE_CONFIGS[crawl_mode]
    mode_instr = get_mode_instruction(crawl_mode)
    max_exhib  = cfg.max_exhibitors
    results    = []

    for expo_name, expo_rank in top_expos[:3]:
        task = Task(
            description=(
                EXPR_PREFIX +
                f"Crawl expo '{expo_name}' ({expo_rank} untuk domain '{domain}'). "
                f"Ekstrak MAKSIMAL {max_exhib} exhibitor. "
                "Untuk setiap exhibitor: crawl website, petakan produk, simpan ke DB. "
                f"Mode instruksi: {mode_instr}"
            ),
            expected_output=f"Daftar max {max_exhib} exhibitor dari {expo_name}.",
            agent=exhibitor_crawler_agent,
        )
        crew = Crew(
            agents=[exhibitor_crawler_agent],
            tasks=[task],
            process=Process.sequential,
            verbose=True,
            max_iter=10,
        )
        try:
            res = crew.kickoff()
            results.append({"expo": expo_name, "rank": expo_rank, "result": str(res)[:500]})
        except Exception as e:
            results.append({"expo": expo_name, "rank": expo_rank, "error": str(e)[:200]})

    return results


def _run_verify_review_phase(domain: str, mode: str, crawl_results: list) -> str:
    """Verification + Master review — synchronous CrewAI."""
    crawl_mode = CrawlMode(mode)

    # Build summary from Celery results for context injection
    crawl_summary = "\n".join([
        f"- {r.get('rank', '?')} '{r.get('expo', '?')}': "
        f"{r.get('qa', {}).get('found', '?')} exhibitor, "
        f"QA: {r.get('qa', {}).get('score', 0):.0%}"
        if not r.get("error") else
        f"- {r.get('rank', '?')} '{r.get('expo', '?')}': ERROR — {r.get('error', '')}"
        for r in crawl_results
    ]) or "Data crawl tidak tersedia — baca langsung dari database."

    task_verify = Task(
        description=(
            EXPR_PREFIX +
            "Gunakan tool 'DB Query Exhibitors' dengan input 'all' untuk mengambil semua "
            "exhibitor yang sudah tersimpan di database. "
            "Verifikasi setiap entri: nama perusahaan, URL, deskripsi produk. "
            "Cek domain dengan tool 'VT Domain Lookup' untuk entri yang mencurigakan. "
            "Tandai entri yang tidak dapat diverifikasi atau memiliki data tidak konsisten.\n\n"
            f"Ringkasan hasil crawl paralel:\n{crawl_summary}"
        ),
        expected_output=(
            "Laporan verifikasi: daftar lengkap exhibitor dengan status "
            "(verified/unverified/suspicious). Ringkasan: total, terverifikasi, flagged."
        ),
        agent=verification_agent,
    )

    task_review = Task(
        description=(
            EXPR_PREFIX +
            f"Review semua hasil riset expo & vendor untuk domain '{domain}'. "
            "Buat ringkasan eksekutif: "
            "(1) Total expo ditemukan, (2) Total exhibitor tersimpan, "
            "(3) Top 5 vendor paling relevan untuk PT GSP, "
            "(4) Rekomendasi tindak lanjut."
        ),
        expected_output=(
            "Ringkasan eksekutif terstruktur dengan top vendor, insight kunci, "
            "dan action items untuk tim PT GSP."
        ),
        agent=master_agent,
        context=[task_verify],
    )

    agents = [master_agent, verification_agent]
    if crawl_mode == CrawlMode.KRITIKAL:
        try:
            from agents.mini_crawler_agent import mini_crawler_agent
            agents.append(mini_crawler_agent)
        except ImportError:
            pass

    crew = Crew(
        agents=agents,
        tasks=[task_verify, task_review],
        process=Process.sequential,
        verbose=True,
        max_iter=12,
    )
    return str(crew.kickoff())


# ── Scout output parser ───────────────────────────────────────────────────────

def _parse_ranked_expos(scout_output: str) -> list:
    """
    Extract RANK_1, RANK_2, RANK_3 expo names from scout output text.
    Falls back to querying the 3 most recent expos from DB.

    Returns: [(expo_name, rank_str), ...]
    """
    expos = []

    for rank in ["RANK_1", "RANK_2", "RANK_3"]:
        # Match: RANK_1: <name> or RANK_1 - <name> or **RANK_1**: <name>
        pattern = rf"\*{{0,2}}{rank}\*{{0,2}}[:\s\-–]+([^\n\r\.\(\*]+)"
        match = re.search(pattern, scout_output, re.IGNORECASE)
        if match:
            name = match.group(1).strip().strip('"\'').strip()
            # Remove trailing punctuation and parenthetical notes
            name = re.split(r"[\(\[\|,]", name)[0].strip()
            if name and len(name) > 3:
                expos.append((name, rank))

    # Fallback: DB query for the 3 most recently added expos
    if len(expos) < 1:
        try:
            from database.connection import get_db
            from database.models import Expo

            db    = get_db()
            recent = db.query(Expo).order_by(Expo.created_at.desc()).limit(3).all()
            for i, expo in enumerate(recent):
                if expo.name:
                    expos.append((expo.name, f"RANK_{i + 1}"))
        except Exception:
            pass

    return expos[:3]


if __name__ == "__main__":
    result = run_expo_intel("cyber security defense", mode="sedang")
    print(result)
