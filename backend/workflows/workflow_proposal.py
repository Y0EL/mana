"""
Workflow IV — Merging Proposal Engine
======================================
Mengambil DUA sumber teknologi → synthesis → tulis 13 BAB → generate PDF + DOCX.

6-Stage Flow:
  Stage 1 — RESEARCH   : Riset source_a dan source_b
  Stage 2 — SYNTHESIS  : Buat produk C baru dari gabungan A + B
  Stage 3 — WRITE      : Tulis 13 BAB proposal (sequential per BAB)
  Stage 4 — VERIFY     : Cek konsistensi teknis dan BoQ
  Stage 5 — APPROVE    : Master agent final gate
  Stage 6 — GENERATE   : doc_generator_tool → PDF + DOCX → simpan DB

WS Events yang di-emit:
  proposal_started
  proposal_research_done
  proposal_synthesis_done
  proposal_bab_done   (payload: bab_number, bab_title)
  proposal_complete   (payload: proposal_id, pdf_path, docx_path)
"""
from __future__ import annotations

import os
import time
from crewai import Crew, Task, Process

from agents.master_agent          import master_agent
from agents.company_intel_agent   import company_intel_agent
from agents.synthesis_agent       import synthesis_agent
from agents.proposal_writer_agent import proposal_writer_agent
from agents.verification_agent    import verification_agent
from tools._event_emitter         import emit
from tools.chromadb_tool          import kb_store, kb_query
from config.settings              import OUTPUT_DIR


# ─── BAB Definitions (reuse dari gen_proposal.py style) ──────────────────────

def _build_bab_defs(
    client_name: str,
    opportunity: str,
    solution_domain: str,
    product_c_context: str,
) -> list[tuple[str, str]]:
    """
    Bangun daftar (bab_title, prompt) untuk 13 BAB proposal.
    product_c_context = hasil synthesis: nama produk C + value prop + arsitektur.
    """
    ctx = (
        f"Klien: {client_name}\n"
        f"Peluang: {opportunity}\n"
        f"Domain Solusi: {solution_domain}\n"
        f"Produk yang Diusulkan:\n{product_c_context}\n\n"
        f"Tulis HANYA konten BAB ini (tanpa judul BAB). "
        f"Bahasa Indonesia formal. Minimal 2 tabel Markdown. "
        f"Minimal 4 sub-bab dengan ## heading. Minimal 2000 kata per BAB.\n\n"
    )

    return [
        ("BAB I — PENDAHULUAN", ctx + (
            "Tulis BAB I PENDAHULUAN yang mencakup:\n"
            "## 1.1 Latar Belakang — konteks masalah, urgensi, tren teknologi\n"
            "## 1.2 Tugas Pokok dan Fungsi Instansi — mandat, struktur, pain points\n"
            "## 1.3 Ruang Lingkup — semua modul/komponen yang dicakup\n"
            "## 1.4 Tujuan dan Sasaran Strategis — KPI table: | Indikator | Target | Metode |\n"
            "## 1.5 Manfaat dan Nilai Tambah — RoSI, before/after\n"
            "## 1.6 Pemangku Kepentingan — tabel 8+ stakeholder\n"
            "## 1.7 Metodologi Penyusunan Proposal"
        )),
        ("BAB II — KERANGKA REGULASI DAN KEPATUHAN HUKUM", ctx + (
            "Tulis BAB II REGULASI yang mencakup:\n"
            "## 2.1 Landasan Hukum — bahas substantif setiap UU/Perpres yang relevan\n"
            "   Tabel: | Regulasi | Substansi | Pasal Kunci | Implikasi Sistem |\n"
            "## 2.2 Standar Keamanan Informasi (ISO 27001:2022, NIST SP 800-207)\n"
            "## 2.3 Standar Teknis dan Forensik Digital (ISO 27037, ISO 27042)\n"
            "## 2.4 Kepatuhan Klasifikasi Data\n"
            "   Tabel: | Klasifikasi | Level Akses | Enkripsi | Retensi |\n"
            "## 2.5 Audit dan Akuntabilitas"
        )),
        ("BAB III — ARSITEKTUR SISTEM", ctx + (
            "Tulis BAB III ARSITEKTUR yang mencakup:\n"
            "## 3.1 Filosofi Desain (Zero Trust, Data Sovereignty, modularity)\n"
            "## 3.2 Arsitektur Makro — 5-layer architecture, tabel per layer\n"
            "## 3.3 Peta Subsistem — tabel semua subsistem dengan fungsi dan teknologi\n"
            "## 3.4 Technology Stack — tabel lengkap frontend/backend/AI/DB/infra\n"
            "## 3.5 Arsitektur Data dan Knowledge Graph\n"
            "## 3.6 Arsitektur Keamanan (Zero Trust, enkripsi, IAM)\n"
            "## 3.7 Alur Data End-to-End\n"
            "## 3.8 Matriks Integrasi Antar Subsistem"
        )),
        ("BAB IV — MODUL PENGUMPULAN DAN ANALISIS DATA", ctx + (
            "Tulis BAB IV tentang data collection dan analysis modules:\n"
            "## 4.1 Arsitektur Data Collection Engine\n"
            "## 4.2 Multi-Source Integration — tabel sumber, metode, frekuensi, volume\n"
            "## 4.3 Data Processing Pipeline — tabel: | Tahap | Tool | Input | Output | Latensi |\n"
            "## 4.4 AI-Powered Analysis Engine — NLP, NER, ML models dengan metrik\n"
            "## 4.5 Knowledge Graph Engine\n"
            "## 4.6 Data Quality dan Verification\n"
            "Referensikan source_a dan source_b dalam penjelasan."
        )),
        ("BAB V — MODUL INTELLIGENCE DAN DECISION SUPPORT", ctx + (
            "Tulis BAB V tentang intelligence dan decision support:\n"
            "## 5.1 Threat/Intelligence Scoring Engine\n"
            "   Tabel: | Dimensi | Bobot | Rentang | Metode Kalkulasi |\n"
            "## 5.2 Predictive Analytics dan Early Warning\n"
            "## 5.3 Explainable AI (XAI) — Human-in-the-Loop framework\n"
            "## 5.4 Case/Investigation Management\n"
            "## 5.5 Reporting dan Dissemination\n"
            "   Tabel format laporan: | Tipe | Trigger | Waktu | Distribusi | Klasifikasi |"
        )),
        ("BAB VI — PLATFORM SOFTWARE: SPESIFIKASI TEKNIS", ctx + (
            "Tulis BAB VI SPESIFIKASI TEKNIS PLATFORM:\n"
            "## 6.1 Arsitektur Microservices — daftar 15+ services\n"
            "   Tabel: | Service | Fungsi | Protocol | Dependencies |\n"
            "## 6.2 Backend Services — spesifikasi per service kunci\n"
            "## 6.3 Frontend Architecture (React, real-time, D3, responsive)\n"
            "## 6.4 Database Architecture\n"
            "   Tabel: | Database | Tipe | Data | Backup | HA | Enkripsi |\n"
            "## 6.5 API Design (REST + GraphQL + Webhook)\n"
            "## 6.6 Security Implementation (OWASP, WAF, pentest)"
        )),
        ("BAB VII — INFRASTRUKTUR HARDWARE DAN JARINGAN", ctx + (
            "Tulis BAB VII INFRASTRUKTUR:\n"
            "## 7.1 Server Infrastructure Specification\n"
            "   Tabel: | Server Role | CPU | RAM | Storage | GPU | Qty | Harga IDR |\n"
            "## 7.2 Storage Architecture (tiers, kapasitas 5 tahun)\n"
            "## 7.3 Network Architecture (segmentasi, NGFW, IDS/IPS)\n"
            "## 7.4 Disaster Recovery (RTO/RPO, DR site, failover)\n"
            "## 7.5 Power dan Cooling\n"
            "## 7.6 BoQ Hardware Lengkap\n"
            "   Tabel: | No | Komponen | Spek | Qty | Satuan | Harga Satuan IDR | Total IDR |"
        )),
        ("BAB VIII — INTEGRASI SUMBER TEKNOLOGI A DAN B", ctx + (
            "Tulis BAB VIII khusus tentang integrasi source_a + source_b:\n"
            "## 8.1 Analisis Sinergi — apa yang A punya dan B tidak, vice versa\n"
            "## 8.2 Arsitektur Integrasi — bagaimana A dan B terhubung di produk C\n"
            "## 8.3 Data Exchange Protocol — format data, API bridge, real-time sync\n"
            "## 8.4 Keunggulan Kompetitif Gabungan vs Solusi Terpisah\n"
            "   Tabel: | Kemampuan | Source A Saja | Source B Saja | Produk C Gabungan |\n"
            "## 8.5 Proof of Concept Plan\n"
            "BAB ini harus SANGAT SPESIFIK tentang bagaimana kedua teknologi digabungkan."
        )),
        ("BAB IX — PROGRAM IMPLEMENTASI DAN ROADMAP", ctx + (
            "Tulis BAB IX IMPLEMENTASI:\n"
            "## 9.1 Metodologi (Agile/Scrumfall hybrid)\n"
            "## 9.2 Fase 1: Fondasi dan Infrastruktur (Bulan 1-3) — detail per minggu\n"
            "## 9.3 Fase 2: Core Platform Development (Bulan 4-9)\n"
            "## 9.4 Fase 3: AI dan Intelligence Modules (Bulan 10-15)\n"
            "## 9.5 Fase 4: UAT dan Integrasi (Bulan 16-18)\n"
            "## 9.6 Fase 5: Go-Live dan Hypercare (Bulan 19-21)\n"
            "## 9.7 Matriks Risiko — tabel 15+ risiko dengan mitigasi\n"
            "Tabel Roadmap Master: | Fase | Durasi | Fokus | Deliverables | Milestone |"
        )),
        ("BAB X — PROGRAM PELATIHAN SDM", ctx + (
            "Tulis BAB X PELATIHAN:\n"
            "## 10.1 Strategi Pelatihan (blended learning)\n"
            "## 10.2 Segmentasi Pengguna\n"
            "   Tabel: | Kelompok | Jabatan | Jumlah | Modul | Durasi | Sertifikasi |\n"
            "## 10.3 Kurikulum Detail (min 4 kelompok dengan jam breakdown)\n"
            "## 10.4 Training Schedule 6 Bulan\n"
            "## 10.5 E-Learning Platform\n"
            "## 10.6 Knowledge Transfer Teknis (runbook, ADR, playbook)"
        )),
        ("BAB XI — DUKUNGAN TEKNIS, SLA, DAN GARANSI", ctx + (
            "Tulis BAB XI SLA:\n"
            "## 11.1 Model Dukungan (3-tier: L1→L2→L3, 24/7 NOC)\n"
            "## 11.2 SLA Komprehensif\n"
            "   Tabel: | Prioritas | Deskripsi | Response | Resolution | Uptime |\n"
            "   P1 Critical (99.9%), P2 High, P3 Medium, P4 Low\n"
            "## 11.3 Monitoring dan Alerting\n"
            "## 11.4 Manajemen Patch dan Update\n"
            "## 11.5 Garansi Software (12 bulan bug fix)\n"
            "## 11.6 Garansi Hardware — tabel per komponen\n"
            "## 11.7 Exit Strategy dan Data Portability"
        )),
        ("BAB XII — BILL OF QUANTITY DAN PENAWARAN HARGA", ctx + (
            "Tulis BAB XII HARGA:\n"
            "## 12.1 Metodologi Estimasi Biaya\n"
            "## 12.2 BoQ Hardware (min 20 item, harga IDR realistis 2026)\n"
            "   Tabel: | No | Komponen | Spek | Qty | Satuan | Harga/Unit IDR | Total IDR |\n"
            "## 12.3 BoQ Software dan Lisensi\n"
            "## 12.4 BoQ Jasa Pengembangan (Man-Month × rate)\n"
            "## 12.5 BoQ Pelatihan\n"
            "## 12.6 Rekap Total Investasi\n"
            "   Tabel: Hardware | Software | Jasa | Pelatihan | Support | Contingency 5% | TOTAL | PPN 11% | TOTAL+PPN\n"
            "## 12.7 Skema Pembayaran Milestone-Based\n"
            "## 12.8 ROI Analysis"
        )),
        ("BAB XIII — PENUTUP DAN KOMITMEN PT GSP", ctx + (
            "Tulis BAB XIII PENUTUP:\n"
            "## 13.1 Rekapitulasi Solusi — ringkasan semua BAB\n"
            "## 13.2 Keunggulan Kompetitif PT GSP — track record, sertifikasi tim\n"
            "## 13.3 Komitmen PT GSP — kualitas, TKDN, keamanan, after-sales\n"
            "## 13.4 Pernyataan Komitmen Formal — 2-3 paragraf formal tinggi\n"
            "## 13.5 Langkah Selanjutnya — undangan presentasi, kontak person\n"
            "Akhiri dengan pernyataan penutup yang meyakinkan."
        )),
    ]


# ─── Main workflow function ───────────────────────────────────────────────────

def run_proposal(
    client_name:           str,
    opportunity:           str,
    source_a:              str = "",
    source_b:              str = "",
    solution_domain:       str = "",
    requirements:          str = "",
    target_client_context: str = "",
) -> dict:
    """
    Generate merging proposal: riset A+B → synthesis → tulis 13 BAB → PDF/DOCX.

    Returns:
        dict dengan keys: proposal_id, docx_path, pdf_path, total_words
    """
    emit({
        "type":            "proposal_started",
        "agent":           "ProposalWriterAgent",
        "client_name":     client_name,
        "opportunity":     opportunity,
        "source_a":        source_a,
        "source_b":        source_b,
    })

    EXPR = (
        "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> "
        "(hanya di Thought). Kemudian kerjakan:\n"
    )

    # ══════════════════════════════════════════════════════════════════
    # STAGE 1 — RESEARCH
    # ══════════════════════════════════════════════════════════════════

    emit({"type": "agent_start", "agent": "CompanyIntelAgent", "workflow": "Proposal — Riset Source A"})

    task_research_a = Task(
        description=(
            EXPR +
            f"Lakukan riset mendalam tentang: '{source_a or solution_domain}'.\n\n"
            f"Cari informasi:\n"
            f"1. Teknologi/produk terkemuka di dunia dalam bidang ini\n"
            f"2. Vendor/perusahaan utama (global + yang ada di Indonesia)\n"
            f"3. Spesifikasi teknis tipikal, komponen utama\n"
            f"4. Harga/estimasi biaya (dalam USD atau IDR)\n"
            f"5. Kekuatan dan kelemahan solusi existing\n"
            f"6. Tren terbaru (2024-2026)\n\n"
            f"Simpan hasil ke knowledge base dengan tag: 'source_a_{_safe_tag(source_a)}'\n"
            f"Konteks klien: {client_name} — {target_client_context or opportunity}"
        ),
        expected_output=(
            "Laporan riset source_a: teknologi, vendor, spesifikasi, harga, kelebihan/kekurangan. "
            "Minimum 800 kata. Konfirmasi sudah tersimpan di KB."
        ),
        agent=company_intel_agent,
    )

    task_research_b = Task(
        description=(
            EXPR +
            f"Lakukan riset mendalam tentang: '{source_b or solution_domain}'.\n\n"
            f"Sama seperti riset sebelumnya tapi untuk source_b:\n"
            f"1. Teknologi/produk terkemuka di bidang '{source_b}'\n"
            f"2. Vendor/perusahaan utama\n"
            f"3. Spesifikasi teknis, komponen\n"
            f"4. Harga/estimasi\n"
            f"5. Kekuatan dan kelemahan\n"
            f"6. Tren 2024-2026\n\n"
            f"Simpan ke KB dengan tag: 'source_b_{_safe_tag(source_b)}'\n"
            f"Konteks klien: {client_name} — {target_client_context or opportunity}"
        ),
        expected_output=(
            "Laporan riset source_b: teknologi, vendor, spesifikasi, harga, kelebihan/kekurangan. "
            "Minimum 800 kata. Konfirmasi sudah tersimpan di KB."
        ),
        agent=company_intel_agent,
        context=[task_research_a],
    )

    crew_research = Crew(
        agents=[company_intel_agent],
        tasks=[task_research_a, task_research_b],
        process=Process.sequential,
        verbose=True,
    )
    crew_research.kickoff()

    emit({"type": "agent_done", "agent": "CompanyIntelAgent", "workflow": "Proposal — Riset Selesai"})
    emit({"type": "proposal_research_done", "source_a": source_a, "source_b": source_b})

    research_a = str(task_research_a.output.raw) if task_research_a.output else ""
    research_b = str(task_research_b.output.raw) if task_research_b.output else ""

    # ══════════════════════════════════════════════════════════════════
    # STAGE 2 — SYNTHESIS
    # ══════════════════════════════════════════════════════════════════

    emit({"type": "agent_start", "agent": "SynthesisAgent", "workflow": "Proposal — Synthesis"})

    task_synthesis = Task(
        description=(
            EXPR +
            f"Kamu sudah punya data riset dua sumber teknologi:\n\n"
            f"SOURCE A: {source_a}\n"
            f"Ringkasan riset A:\n{research_a[:1500]}\n\n"
            f"SOURCE B: {source_b}\n"
            f"Ringkasan riset B:\n{research_b[:1500]}\n\n"
            f"TUGAS ANDA:\n"
            f"Berdasarkan data di atas, ciptakan PRODUK C yang menggabungkan keduanya.\n\n"
            f"Output yang WAJIB:\n"
            f"1. **NAMA PRODUK C** — nama profesional yang mencerminkan gabungan A+B\n"
            f"2. **TAGLINE** — 1 kalimat kuat\n"
            f"3. **VALUE PROPOSITION** — mengapa C lebih baik dari A atau B terpisah (3-5 poin)\n"
            f"4. **SINERGI UTAMA** — tabel: | Kemampuan A | Kemampuan B | Hasil Gabungan C |\n"
            f"5. **ARSITEKTUR TINGKAT TINGGI** — komponen utama produk C\n"
            f"6. **TARGET USE CASES** — 3-5 skenario konkret untuk {client_name}\n"
            f"7. **OUTLINE 13 BAB** — judul setiap BAB yang disesuaikan dengan produk C\n"
            f"8. **ESTIMASI NILAI PRODUK** — range harga dalam IDR\n\n"
            f"Konteks klien: {client_name} | Domain: {solution_domain} | {requirements}"
        ),
        expected_output=(
            "Dokumen synthesis lengkap dengan semua 8 elemen di atas. "
            "Produk C harus terasa INOVATIF namun DAPAT DIIMPLEMENTASIKAN. "
            "Minimum 1200 kata."
        ),
        agent=synthesis_agent,
    )

    crew_synthesis = Crew(
        agents=[synthesis_agent],
        tasks=[task_synthesis],
        process=Process.sequential,
        verbose=True,
    )
    crew_synthesis.kickoff()

    emit({"type": "agent_done", "agent": "SynthesisAgent", "workflow": "Proposal — Synthesis Selesai"})

    synthesis_output = str(task_synthesis.output.raw) if task_synthesis.output else ""
    emit({"type": "proposal_synthesis_done", "product_c_preview": synthesis_output[:300]})

    # ══════════════════════════════════════════════════════════════════
    # STAGE 3 — WRITE (per BAB)
    # ══════════════════════════════════════════════════════════════════

    emit({"type": "agent_start", "agent": "ProposalWriterAgent", "workflow": "Proposal — Penulisan BAB"})

    bab_defs = _build_bab_defs(
        client_name=client_name,
        opportunity=opportunity,
        solution_domain=solution_domain,
        product_c_context=synthesis_output,
    )

    chapters: dict[str, str] = {}

    for bab_number, (bab_title, bab_prompt) in enumerate(bab_defs, start=1):
        emit({
            "type":       "proposal_bab_done",
            "bab_number": bab_number,
            "bab_title":  bab_title,
            "status":     "writing",
        })

        task_bab = Task(
            description=EXPR + bab_prompt,
            expected_output=(
                f"Konten {bab_title} dalam Bahasa Indonesia formal, "
                f"minimum 2000 kata, dengan tabel Markdown dan sub-bab ## heading."
            ),
            agent=proposal_writer_agent,
        )

        crew_bab = Crew(
            agents=[proposal_writer_agent],
            tasks=[task_bab],
            process=Process.sequential,
            verbose=True,
        )
        crew_bab.kickoff()

        bab_content = str(task_bab.output.raw) if task_bab.output else f"[Konten {bab_title} tidak tersedia]"
        chapters[bab_title] = bab_content

        emit({
            "type":       "proposal_bab_done",
            "bab_number": bab_number,
            "bab_title":  bab_title,
            "status":     "done",
            "word_count": len(bab_content.split()),
        })

        time.sleep(1)  # brief pause antara BAB

    emit({"type": "agent_done", "agent": "ProposalWriterAgent", "workflow": "Proposal — Semua BAB Selesai"})

    # ══════════════════════════════════════════════════════════════════
    # STAGE 4 — VERIFY
    # ══════════════════════════════════════════════════════════════════

    emit({"type": "agent_start", "agent": "VerificationAgent", "workflow": "Proposal — Verifikasi"})

    chapters_preview = "\n\n".join(
        f"### {title}\n{content[:400]}..."
        for title, content in list(chapters.items())[:5]
    )

    task_verify = Task(
        description=(
            EXPR +
            f"Review dan verifikasi proposal untuk '{client_name}'.\n\n"
            f"Preview 5 BAB pertama:\n{chapters_preview}\n\n"
            f"Cek:\n"
            f"1. Konsistensi teknis antar BAB (tidak ada kontradiksi)\n"
            f"2. BoQ dan harga — apakah realistis untuk tahun 2026?\n"
            f"3. Klaim teknis — apakah dapat diimplementasikan?\n"
            f"4. Kelengkapan: apakah semua 13 BAB sudah tercakup?"
        ),
        expected_output=(
            "Laporan QA singkat: apa yang OK, apa yang perlu diperbaiki. "
            "Jika ada koreksi minor pada konten, tuliskan koreksinya."
        ),
        agent=verification_agent,
    )

    crew_verify = Crew(
        agents=[verification_agent],
        tasks=[task_verify],
        process=Process.sequential,
        verbose=True,
    )
    crew_verify.kickoff()
    emit({"type": "agent_done", "agent": "VerificationAgent"})

    # ══════════════════════════════════════════════════════════════════
    # STAGE 5 — APPROVE
    # ══════════════════════════════════════════════════════════════════

    emit({"type": "agent_start", "agent": "MasterAgent", "workflow": "Proposal — Final Approval"})

    task_approve = Task(
        description=(
            EXPR +
            f"Final review dan approval proposal '{opportunity}' untuk '{client_name}'.\n"
            f"Proposal sudah melalui QA. Approve atau minta 1x revisi minor.\n"
            f"Berikan penilaian: readiness score (0-100) dan catatan singkat."
        ),
        expected_output="Approval dengan readiness score dan catatan final.",
        agent=master_agent,
        context=[task_verify],
    )

    crew_approve = Crew(
        agents=[master_agent],
        tasks=[task_approve],
        process=Process.sequential,
        verbose=True,
    )
    crew_approve.kickoff()
    emit({"type": "agent_done", "agent": "MasterAgent"})

    # ══════════════════════════════════════════════════════════════════
    # STAGE 6 — GENERATE (Python code, bukan agent)
    # ══════════════════════════════════════════════════════════════════

    emit({"type": "agent_start", "agent": "DocGenerator", "workflow": "Proposal — Generate DOCX+PDF"})

    from tools.doc_generator_tool import generate_proposal_docx, _soffice_convert_to_pdf
    import re, hashlib, json
    from datetime import datetime

    # Generate ref_no
    now    = datetime.utcnow()
    ref_no = f"GSP-PROP-{now.strftime('%Y%m')}-{now.strftime('%d%H%M')}"

    docx_path = ""
    pdf_path  = ""

    try:
        docx_path = generate_proposal_docx(
            client_name=client_name,
            opportunity=opportunity,
            solution_domain=solution_domain,
            chapters=chapters,
            ref_no=ref_no,
            classification="RAHASIA",
        )
    except Exception as exc:
        print(f"[workflow_proposal] DOCX generation error: {exc}")
        docx_path = ""

    if docx_path:
        try:
            pdf_path = _soffice_convert_to_pdf(docx_path)
        except RuntimeError:
            pdf_path = ""  # LibreOffice tidak tersedia — DOCX sudah cukup

    # ── Simpan ke DB ─────────────────────────────────────────────────
    total_words = sum(len(c.split()) for c in chapters.values())
    proposal_id = _save_proposal_to_db(
        client_name=client_name,
        opportunity=opportunity,
        solution_domain=solution_domain,
        chapters=chapters,
        docx_path=docx_path,
        pdf_path=pdf_path,
        ref_no=ref_no,
    )

    emit({
        "type":        "agent_done",
        "agent":       "DocGenerator",
        "workflow":    "Proposal — Generate Selesai",
    })

    emit({
        "type":        "proposal_complete",
        "proposal_id": proposal_id,
        "pdf_path":    pdf_path  or docx_path,
        "docx_path":   docx_path,
        "ref_no":      ref_no,
        "total_words": total_words,
        "bab_count":   len(chapters),
    })

    return {
        "proposal_id": proposal_id,
        "docx_path":   docx_path,
        "pdf_path":    pdf_path,
        "ref_no":      ref_no,
        "total_words": total_words,
        "bab_count":   len(chapters),
    }


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _safe_tag(text: str) -> str:
    import re
    return re.sub(r"[^a-zA-Z0-9]", "_", str(text))[:20].lower()


def _save_proposal_to_db(
    client_name: str,
    opportunity: str,
    solution_domain: str,
    chapters: dict[str, str],
    docx_path: str,
    pdf_path: str,
    ref_no: str,
) -> int | None:
    """Simpan proposal ke DB. Return proposal.id."""
    try:
        import json, hashlib
        from database.connection import get_db
        from database.models import Proposal

        db       = get_db()
        content  = json.dumps(chapters, ensure_ascii=False)
        chash    = hashlib.md5(content.encode()).hexdigest()

        proposal = Proposal(
            client_name=client_name,
            opportunity=opportunity,
            solution_domain=solution_domain,
            content=content,
            content_hash=chash,
            status="final",
            version=1,
            pdf_path=pdf_path  or None,
            docx_path=docx_path or None,
        )
        db.add(proposal)
        db.commit()
        db.refresh(proposal)
        return proposal.id
    except Exception as exc:
        print(f"[workflow_proposal] WARNING: gagal simpan ke DB: {exc}")
        return None


if __name__ == "__main__":
    result = run_proposal(
        client_name="BADAN NASIONAL PENANGGULANGAN TERORISME (BNPT)",
        opportunity="Platform Intelijen Terpadu ATLAS-BNPT 2026",
        source_a="AI-based threat analysis and NLP intelligence processing",
        source_b="Ground sensor network and IoT border surveillance",
        solution_domain="counter-terrorism intelligence",
        requirements="Integrasi 8 instansi mitra, real-time dashboard, KUHAP compliant",
    )
    print(result)
