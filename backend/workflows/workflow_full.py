"""
Full Workflow — chain semua 4 workflow secara berurutan.
Output: data di PostgreSQL + ChromaDB + laporan PDF final.

Flow:
  1. Workflow I  : Expo Intel (scout → parallel crawl → verify)
  2. Workflow II : Deep Dive top exhibitor dari DB
  3. Workflow III: Store semua intel ke KB
  4. Workflow IV : Generate proposal/laporan
  5. PDF Export  : Semua output digabung jadi 1 laporan PDF
"""
import os
from datetime import datetime
from config.settings import OUTPUT_DIR
from tools.pdf_tool import generate_report_pdf


def run_full_workflow(
    domain: str,
    mode: str = "sedang",
    test_mode: bool = False,
) -> str:
    """
    Jalankan semua 4 workflow dari awal sampai akhir.

    Args:
        domain:    Domain bisnis, misal 'cyber security defense surveillance'
        mode:      'rendah' | 'sedang' | 'berpikir' | 'kritikal'
        test_mode: True = batasi scope (3 expo, 3 exhibitor, 1 deep dive)
    """
    results   = {}
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    domain_slug = domain.replace(" ", "_")[:30]

    print(f"\n{'='*60}")
    print(f"FULL WORKFLOW — PT GSP AGENTIC AI")
    print(f"Domain  : {domain}")
    print(f"Mode    : {mode.upper()}")
    print(f"Started : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")

    # ─────────────────────────────────────────
    # PHASE 1 — Workflow I: Expo Intel
    # ─────────────────────────────────────────
    print(">>> PHASE 1: Expo & Vendor Intelligence\n")
    from workflows.workflow_expo_intel import run_expo_intel

    if test_mode:
        _patch_test_scope()

    expo_result = run_expo_intel(domain, mode=mode)
    results["1. Expo & Vendor Intelligence"] = str(expo_result)
    print(f"\n[PHASE 1 DONE]\n")

    # ─────────────────────────────────────────
    # PHASE 2 — Workflow II: Deep Dive top exhibitor
    # ─────────────────────────────────────────
    print(">>> PHASE 2: Company Deep Dive\n")
    from workflows.workflow_deep_dive import run_deep_dive
    from database.repositories import exhibitor_repo

    top_exhibitors = exhibitor_repo.list_exhibitors(expo_id=None)
    limit = 1 if test_mode else 3

    deep_dive_texts = []
    for exhibitor in top_exhibitors[:limit]:
        print(f"  Deep dive: {exhibitor.company_name}")
        dive = run_deep_dive(
            company_name=exhibitor.company_name,
            company_url=exhibitor.website_url or "",
            context=domain,
        )
        deep_dive_texts.append(f"### {exhibitor.company_name}\n\n{dive}")
        print(f"  [DONE] {exhibitor.company_name}\n")

    if deep_dive_texts:
        results["2. Company Deep Dive"] = "\n\n---\n\n".join(deep_dive_texts)
    else:
        results["2. Company Deep Dive"] = "Tidak ada exhibitor tersimpan di DB untuk di-dive."

    print(f"\n[PHASE 2 DONE]\n")

    # ─────────────────────────────────────────
    # PHASE 3 — Workflow III: Store ke KB
    # ─────────────────────────────────────────
    print(">>> PHASE 3: Knowledge Base Administration\n")
    from crewai import Crew, Task, Process
    from agents.admin_agent import admin_agent
    from agents.master_agent import master_agent as _master_kb
    import json

    kb_content = str(expo_result)
    if deep_dive_texts:
        kb_content += "\n\n---\n\n" + "\n\n".join(deep_dive_texts)

    task_kb = Task(
        description=(
            f"Simpan hasil riset berikut ke knowledge base dengan doc_id "
            f"'intel_{domain_slug}_{timestamp}'.\n\n"
            f"Konten yang disimpan:\n{kb_content[:800]}...\n\n"
            f"Gunakan tool 'KB Store' untuk menyimpan. "
            f"Setelah tersimpan, konfirmasi doc_id dan jumlah karakter yang disimpan."
        ),
        expected_output=f"Konfirmasi: intel_{domain_slug}_{timestamp} tersimpan ke knowledge base.",
        agent=admin_agent,
    )

    _crew_kb = Crew(
        agents=[admin_agent],
        tasks=[task_kb],
        process=Process.sequential,
        verbose=True,
    )
    _crew_kb.kickoff()

    results["3. Knowledge Base"] = f"Intel tersimpan ke KB: intel_{domain_slug}_{timestamp}"
    print(f"\n[PHASE 3 DONE]\n")

    # ─────────────────────────────────────────
    # PHASE 4 — Workflow IV: Proposal / Laporan
    # ─────────────────────────────────────────
    print(">>> PHASE 4: Intelligence Report Generation\n")
    from workflows.workflow_proposal import run_proposal

    company_names = [e.company_name for e in top_exhibitors[:limit]] if top_exhibitors else ["vendor terkait"]
    company_list  = ", ".join(company_names)

    if test_mode:
        # Test mode: ringkasan singkat, bukan full proposal 8 seksi
        from crewai import Crew, Task, Process
        from agents.proposal_writer_agent import proposal_writer_agent
        from agents.master_agent import master_agent as _master

        _task = Task(
            description=(
                f"Berdasarkan hasil riset yang sudah ada di context (JANGAN lakukan search baru), "
                f"buat ringkasan intelijen singkat (maksimal 500 kata) untuk:\n"
                f"- Domain: {domain}\n"
                f"- Perusahaan yang diriset: {company_list}\n"
                f"Sertakan: top 3 vendor rekomendasi dan action items untuk PT GSP. "
                f"Gunakan HANYA informasi dari context — tidak perlu tool apapun."
            ),
            expected_output="Ringkasan intelijen 300-500 kata dengan rekomendasi vendor dan action items.",
            agent=_master,
        )
        _crew = Crew(
            agents=[_master],
            tasks=[_task],
            process=Process.sequential,
            verbose=True,
        )
        proposal = _crew.kickoff()
    else:
        proposal = run_proposal(
            client_name="PT GSP — Internal Intelligence",
            opportunity=f"Vendor & Expo Landscape: {domain}",
            solution_domain=domain,
            requirements=(
                f"Buat laporan intelijen komprehensif berdasarkan hasil riset berikut:\n"
                f"- Domain: {domain}\n"
                f"- Perusahaan yang diriset: {company_list}\n"
                f"- Sertakan rekomendasi vendor prioritas untuk PT GSP\n"
                f"- Sertakan action items untuk tim bisnis"
            ),
        )
    results["4. Intelligence Report & Proposal"] = str(proposal)
    print(f"\n[PHASE 4 DONE]\n")

    # ─────────────────────────────────────────
    # PHASE 5 — PDF Export
    # ─────────────────────────────────────────
    print(">>> PHASE 5: Generating PDF Report\n")

    pdf_path = os.path.join(
        OUTPUT_DIR,
        f"full_report_{domain_slug}_{timestamp}.pdf",
    )

    generate_report_pdf(
        sections=results,
        output_path=pdf_path,
        title=f"GSP Intelligence Report: {domain.title()}",
    )

    print(f"\n[PHASE 5 DONE] PDF: {pdf_path}\n")

    # ─────────────────────────────────────────
    # PHASE 6 — DB Verification
    # ─────────────────────────────────────────
    print(">>> PHASE 6: Database Verification\n")

    db_report_path = os.path.join(OUTPUT_DIR, f"db_report_{timestamp}.txt")
    db_report      = _generate_db_report()

    with open(db_report_path, "w", encoding="utf-8") as f:
        f.write(db_report)
    print(db_report)
    print(f"\n[PHASE 6 DONE] DB report: {db_report_path}\n")

    summary = (
        f"\n{'='*60}\n"
        f"FULL WORKFLOW SELESAI\n"
        f"{'='*60}\n"
        f"Domain  : {domain}\n"
        f"Mode    : {mode.upper()}\n"
        f"Selesai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"\nOutput Files:\n"
        f"  PDF       : {pdf_path}\n"
        f"  MD        : {OUTPUT_DIR}/proposal_PT_GSP_-_Internal_Intelligence.md\n"
        f"  DB Report : {db_report_path}\n"
        f"  Log       : output/test_full.log\n"
        f"\nDatabase:\n"
        f"  PostgreSQL: expos + exhibitors + company_profiles + agent_logs\n"
        f"  ChromaDB  : expo_intel + deep_dive docs\n"
        f"{'='*60}\n"
    )
    print(summary)
    return summary


def _generate_db_report() -> str:
    """Query semua tabel DB dan return formatted report string."""
    from database.connection import get_db
    from database.models import Expo, Exhibitor, CompanyProfile, AgentLog

    db    = get_db()
    lines = []
    sep   = "=" * 60

    lines.append(sep)
    lines.append("DATABASE VERIFICATION REPORT")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(sep)

    # Expos
    expos = db.query(Expo).order_by(Expo.created_at.desc()).limit(20).all()
    lines.append(f"\n[EXPOS] Total tersimpan (last 20): {len(expos)}")
    lines.append("-" * 40)
    for e in expos:
        lines.append(f"  [{e.id}] {e.name}")
        lines.append(f"        URL      : {e.url or '-'}")
        lines.append(f"        Lokasi   : {e.location or '-'}")
        lines.append(f"        Kategori : {e.category or '-'}")
        lines.append(f"        Sumber   : {e.source or '-'}")
        lines.append(f"        Dibuat   : {e.created_at}")

    # Exhibitors
    exhibitors = db.query(Exhibitor).order_by(Exhibitor.created_at.desc()).limit(30).all()
    lines.append(f"\n[EXHIBITORS] Total tersimpan (last 30): {len(exhibitors)}")
    lines.append("-" * 40)
    for ex in exhibitors:
        lines.append(f"  [{ex.id}] {ex.company_name}")
        lines.append(f"        URL     : {ex.website_url or '-'}")
        lines.append(f"        Expo ID : {ex.expo_id or '-'}")
        lines.append(f"        Produk  : {(ex.products_summary or '-')[:120]}")
        lines.append(f"        Dibuat  : {ex.created_at}")

    # Company Profiles
    companies = db.query(CompanyProfile).order_by(CompanyProfile.created_at.desc()).limit(10).all()
    lines.append(f"\n[COMPANY PROFILES] Total tersimpan (last 10): {len(companies)}")
    lines.append("-" * 40)
    for c in companies:
        lines.append(f"  [{c.id}] {c.company_name}")
        lines.append(f"        URL      : {c.website_url or '-'}")
        lines.append(f"        Prospek  : {(c.indonesia_prospect or '-')[:120]}")
        lines.append(f"        Status   : {c.status.value if c.status else '-'}")
        lines.append(f"        Dibuat   : {c.created_at}")

    # Agent Logs (last 10)
    logs = db.query(AgentLog).order_by(AgentLog.created_at.desc()).limit(10).all()
    lines.append(f"\n[AGENT LOGS] Last 10 aktivitas:")
    lines.append("-" * 40)
    for lg in logs:
        lines.append(f"  [{lg.id}] {lg.created_at} | {lg.agent_name} | {lg.workflow or '-'}")
        lines.append(f"        Task: {(lg.task_description or '-')[:80]}")

    lines.append(f"\n{sep}")
    lines.append("END OF DB REPORT")
    lines.append(sep)

    return "\n".join(lines)


def _patch_test_scope():
    """Temporary monkey-patch untuk batasi scope di test mode."""
    import workflows.workflow_expo_intel as wf
    _orig = wf.run_expo_intel.__wrapped__ if hasattr(wf.run_expo_intel, "__wrapped__") else None

    # Inject "minimal 3 expo, max 3 exhibitor" ke semua task descriptions via env var
    os.environ["GSP_TEST_MODE"] = "1"
    os.environ["GSP_TEST_MAX_EXPO"] = "3"
    os.environ["GSP_TEST_MAX_EXHIBITOR"] = "3"


if __name__ == "__main__":
    result = run_full_workflow(
        domain="cyber security defense surveillance",
        mode="sedang",
        test_mode=True,
    )
    print(result)
