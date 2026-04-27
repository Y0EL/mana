"""
Workflow II — Correspondence Automation
Alur: Trigger → Agent draft 2 varian email → Simpan ke DB → WS event

Output: 2 draft teks email (BUKAN PDF) yang bisa dipilih user di Draft Board.
  - Draft A: Pendekatan formal / B2G professional
  - Draft B: Pendekatan value-driven / outcome-focused (lebih langsung ke poin)

PDF tidak dibuat di sini. PDF hanya untuk Proposal (Segment 4).
"""
from __future__ import annotations

from datetime import datetime
from crewai import Crew, Task, Process

from agents.correspondence_agent import correspondence_agent
from tools._event_emitter import emit
from database.repositories import correspondence_repo
from database.connection import get_db
from database.models import Exhibitor, Correspondence

_ROMAN_MONTH = {
    1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI",
    7: "VII", 8: "VIII", 9: "IX", 10: "X", 11: "XI", 12: "XII",
}


def _generate_ref_no() -> str:
    db    = get_db()
    now   = datetime.utcnow()
    count = db.query(Correspondence).count() + 1
    return f"{count:03d}/GSP/BI/{_ROMAN_MONTH[now.month]}/{now.year}"


def _parse_output(output: str, company_name: str) -> tuple[str, str]:
    """
    Ekstrak (subject, body) dari output agent.
    Format yang diharapkan:
        PERIHAL: [judul]
        ---
        [paragraf-paragraf isi email]
    """
    output = str(output).strip()
    subject = f"Permohonan Informasi dan Potensi Kerjasama — {company_name}"
    body    = output

    if "PERIHAL:" in output and "---" in output:
        parts = output.split("---", 1)
        for line in parts[0].split("\n"):
            if "PERIHAL:" in line:
                candidate = line.replace("PERIHAL:", "").strip()
                if candidate:
                    subject = candidate
                break
        body = parts[1].strip() if len(parts) > 1 else output

    return subject, body


def run_correspondence(exhibitor_id: int) -> dict:
    """
    Jalankan workflow korespondensi untuk satu exhibitor.

    Menghasilkan DUA draft email (teks):
      - body_a : Formal / B2G professional
      - body_b : Value-driven / direct

    Draft disimpan ke DB. User memilih lewat endpoint /select.
    TIDAK menghasilkan PDF.
    """
    db = get_db()

    exhibitor = db.query(Exhibitor).filter(Exhibitor.id == exhibitor_id).first()
    if not exhibitor:
        return {"error": f"Exhibitor ID {exhibitor_id} tidak ditemukan."}

    company_name = exhibitor.company_name or "Perusahaan"
    products     = exhibitor.products_summary or "produk/solusi terkait teknologi."
    website      = exhibitor.website_url or ""

    emit({
        "type":     "agent_start",
        "agent":    "CorrespondenceAgent",
        "workflow": "Workflow II — Korespondensi",
        "company":  company_name,
    })

    EXPR = "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> (hanya di Thought). Kemudian:\n"

    CONTEXT = (
        f"Kamu sedang menulis email outreach dari PT Gemilang Satria Perkasa (PT GSP) "
        f"kepada {company_name}.\n\n"
        f"Profil {company_name}:\n"
        f"  Website  : {website or 'tidak diketahui'}\n"
        f"  Produk   : {products}\n\n"
        f"PT GSP mengembangkan platform ATLAS-BNPT (Antiterorism Threat Linkage Analysis System) "
        f"untuk Badan Nasional Penanggulangan Terorisme. Kami mencari vendor teknologi yang sesuai.\n\n"
        f"FORMAT OUTPUT WAJIB:\n"
        f"PERIHAL: [judul email dalam satu baris]\n"
        f"---\n"
        f"[isi email — 2-4 paragraf]\n\n"
        f"JANGAN tulis salam pembuka ('Dengan hormat,'), penutup, atau nama pengirim — sistem akan menambahkannya.\n"
        f"Maksimum 4 paragraf."
    )

    # ── Task A — Formal / B2G professional ─────────────────────────────────
    task_a = Task(
        description=(
            EXPR
            + "TULIS DRAFT A — Gaya FORMAL / B2G PROFESSIONAL.\n\n"
            + CONTEXT
            + "\n\nDraft A harus:\n"
            "- Nada resmi seperti surat dinas\n"
            "- Memperkenalkan PT GSP dan konteks ATLAS-BNPT dulu\n"
            "- Meminta informasi produk secara formal\n"
            "- Mengundang untuk presentasi/meeting"
        ),
        expected_output=(
            "PERIHAL: [judul]\n---\n[paragraf formal 2-4 paragraf]"
        ),
        agent=correspondence_agent,
    )

    # ── Task B — Value-driven / direct ──────────────────────────────────────
    task_b = Task(
        description=(
            EXPR
            + "TULIS DRAFT B — Gaya VALUE-DRIVEN / LANGSUNG KE POIN.\n\n"
            + CONTEXT
            + "\n\nDraft B harus:\n"
            "- Buka langsung dengan mengapa produk mereka menarik untuk kasus kita\n"
            "- Lebih singkat dan impact-focused\n"
            "- Highlight kecocokan teknis antara solusi mereka dengan kebutuhan ATLAS-BNPT\n"
            "- Closing dengan clear call-to-action"
        ),
        expected_output=(
            "PERIHAL: [judul]\n---\n[paragraf value-driven 2-3 paragraf, lebih singkat dari Draft A]"
        ),
        agent=correspondence_agent,
    )

    crew = Crew(
        agents=[correspondence_agent],
        tasks=[task_a, task_b],
        process=Process.sequential,
        verbose=True,
    )
    crew.kickoff()

    emit({"type": "agent_done", "agent": "CorrespondenceAgent", "company": company_name})

    # Ambil output per task
    raw_a = str(task_a.output.raw) if task_a.output else ""
    raw_b = str(task_b.output.raw) if task_b.output else ""

    subject_a, body_a = _parse_output(raw_a, company_name)
    subject_b, body_b = _parse_output(raw_b, company_name)

    # Pakai subject dari Draft A sebagai subject utama
    subject = subject_a
    ref_no  = _generate_ref_no()

    # Simpan ke DB — body = body_a default (sebelum user pilih)
    corr, _ = correspondence_repo.save_draft({
        "company_id":       exhibitor_id,
        "type":             "inquiry",
        "subject":          subject,
        "body":             body_a,
        "body_a":           body_a,
        "body_b":           body_b,
        "selected_variant": "a",
        "ref_no":           ref_no,
        "recipient_org":    company_name,
    })

    emit({
        "type":    "correspondence_drafted",
        "id":      corr.id,
        "company": company_name,
        "subject": subject,
        "ref_no":  ref_no,
        "has_draft_b": bool(body_b),
    })

    return {
        "id":          corr.id,
        "subject":     subject,
        "ref_no":      ref_no,
        "company":     company_name,
        "draft_a_preview": body_a[:200] + "..." if len(body_a) > 200 else body_a,
        "draft_b_preview": body_b[:200] + "..." if len(body_b) > 200 else body_b,
    }
