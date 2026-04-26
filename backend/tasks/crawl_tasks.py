"""
Celery Tasks — parallel expo crawl with self-correction QA loop.

Each crawl_expo_task:
  1. Runs CrewAI exhibitor_crawler_agent for ONE expo
  2. Scores the result (QA: coverage + completeness)
  3. Retries with stronger mode if score < QA_THRESHOLD (max 2 retries)

Worker startup:
  cd backend && celery -A celery_app worker -l info -c 4
"""
import os
from datetime import datetime
from celery_app import celery_app

QA_THRESHOLD = 0.60   # 60% minimum quality score before accepting result


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _emit(payload: dict):
    """Emit event via _event_emitter (publishes in-process + Redis)."""
    try:
        from tools._event_emitter import emit
        emit(payload)
    except Exception:
        pass


@celery_app.task(bind=True, max_retries=2, name="tasks.crawl_expo")
def crawl_expo_task(
    self,
    expo_name: str,
    expo_rank: str,
    domain: str,
    mode: str = "sedang",
    retry_mode: str = None,
):
    """
    Crawl one expo in a Celery worker (true OS-level parallelism).
    Self-corrects if QA score < QA_THRESHOLD by retrying with deeper mode.
    """
    # Attach CrewAI hooks so llm/tool events flow through Redis to frontend
    try:
        from api.ws_events import attach_crewai_hooks
        attach_crewai_hooks()
    except Exception:
        pass

    effective_mode = retry_mode or mode
    retry_count = self.request.retries

    _emit({
        "type":      "task_start",
        "agent":     "Expo Exhibitor Crawler",
        "task":      (
            f"{'[RETRY ' + str(retry_count) + '/2] ' if retry_count else ''}"
            f"Crawl {expo_rank}: {expo_name} | mode={effective_mode.upper()}"
        ),
        "timestamp": _now(),
    })

    try:
        result_text = _run_single_expo_crawl(expo_name, expo_rank, domain, effective_mode)
    except Exception as exc:
        _emit({
            "type":      "task_done",
            "agent":     "Expo Exhibitor Crawler",
            "task":      f"GAGAL crawl {expo_name}",
            "output":    str(exc)[:300],
            "timestamp": _now(),
        })
        if retry_count < self.max_retries:
            raise self.retry(exc=exc, countdown=15)
        return {"expo": expo_name, "rank": expo_rank, "error": str(exc)[:200]}

    # ── QA check ────────────────────────────────────────────────────────────
    qa = _qa_check(expo_name)

    _emit({
        "type":      "task_done",
        "agent":     "Intelligence Verification & Quality Assurance Analyst",
        "task":      f"QA check {expo_name}",
        "output":    (
            f"Score: {qa['score']:.0%} | "
            f"{qa['found']} exhibitor | "
            f"Completeness: {qa['completeness']:.0%}"
        ),
        "timestamp": _now(),
    })

    # ── Self-correction: retry with deeper mode if QA score too low ─────────
    if qa["score"] < QA_THRESHOLD and retry_count < self.max_retries:
        next_mode = "berpikir" if effective_mode != "berpikir" else "kritikal"
        _emit({
            "type":      "task_start",
            "agent":     "QA & Self-Correction Specialist",
            "task":      (
                f"QA FAIL ({qa['score']:.0%} < {QA_THRESHOLD:.0%}) "
                f"→ koreksi {expo_name} [retry {retry_count + 1}/2, mode={next_mode.upper()}]"
            ),
            "timestamp": _now(),
        })
        raise self.retry(
            countdown=5,
            kwargs={
                "expo_name":  expo_name,
                "expo_rank":  expo_rank,
                "domain":     domain,
                "mode":       mode,
                "retry_mode": next_mode,
            },
        )

    return {
        "expo":   expo_name,
        "rank":   expo_rank,
        "result": str(result_text)[:500],
        "qa":     qa,
    }


# ── Internal helpers ─────────────────────────────────────────────────────────

def _run_single_expo_crawl(expo_name: str, expo_rank: str, domain: str, mode: str) -> str:
    """Run a single-agent CrewAI crew to crawl ONE expo for exhibitors."""
    from crewai import Crew, Task, Process
    from agents.exhibitor_crawler_agent import exhibitor_crawler_agent
    from config.crawl_modes import CrawlMode, MODE_CONFIGS, get_mode_instruction

    cfg       = MODE_CONFIGS[CrawlMode(mode)]
    mode_instr = get_mode_instruction(CrawlMode(mode))
    max_exhib  = cfg.max_exhibitors

    task = Task(
        description=(
            "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> "
            "(hanya di Thought, bukan di Action Input). Kemudian kerjakan:\n"
            f"Crawl expo: '{expo_name}' ({expo_rank} untuk domain '{domain}'). "
            f"Kunjungi website expo, ekstrak MAKSIMAL {max_exhib} exhibitor. "
            "Untuk setiap exhibitor: cek domain, crawl website, petakan produk, simpan ke DB. "
            f"Mode instruksi: {mode_instr}"
        ),
        expected_output=(
            f"Daftar max {max_exhib} exhibitor dari {expo_name}: "
            "nama, URL, produk, status DB."
        ),
        agent=exhibitor_crawler_agent,
    )

    crew = Crew(
        agents=[exhibitor_crawler_agent],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
        max_iter=10,
    )
    return str(crew.kickoff())


def _qa_check(expo_name: str) -> dict:
    """
    QA scoring:
      coverage     = min(1.0, found / target_8)   → weight 60%
      completeness = exhibitors with url+products / total  → weight 40%
      score        = coverage * 0.6 + completeness * 0.4
    """
    try:
        from database.connection import get_db
        from database.models import Expo, Exhibitor

        db = get_db()
        expo = (
            db.query(Expo)
            .filter(Expo.name.ilike(f"%{expo_name[:25]}%"))
            .order_by(Expo.created_at.desc())
            .first()
        )
        if not expo:
            return {"score": 0.0, "found": 0, "completeness": 0.0}

        exhibitors = db.query(Exhibitor).filter(Exhibitor.expo_id == expo.id).all()
        found = len(exhibitors)
        if found == 0:
            return {"score": 0.0, "found": 0, "completeness": 0.0}

        complete = sum(
            1 for e in exhibitors
            if e.website_url and e.products_summary
        )
        completeness = complete / found
        coverage = min(1.0, found / 8)
        score = coverage * 0.6 + completeness * 0.4

        return {"score": score, "found": found, "completeness": completeness}

    except Exception as exc:
        return {"score": 0.0, "found": 0, "completeness": 0.0, "error": str(exc)[:100]}
