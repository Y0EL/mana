"""
Workflow III — Pre-Meeting Company Deep Dive
Alur: Riset → Verifikasi → Ringkasan → Simpan DB → Emit WS

Output:
  - Konten terstruktur tersimpan ke CompanyProfile.profile_data (JSON)
  - WS events: deep_dive_started → deep_dive_done
  - Return: dict dengan company_id dan preview
"""
from __future__ import annotations
from crewai import Crew, Task, Process
from agents.master_agent import master_agent
from agents.company_intel_agent import company_intel_agent
from agents.verification_agent import verification_agent
from tools._event_emitter import emit


def run_deep_dive(
    company_name: str,
    company_url:  str = "",
    context:      str = "",
    company_id:   int | None = None,   # Exhibitor ID jika tersedia
) -> dict:
    """
    Jalankan deep dive riset untuk perusahaan yang akan di-meeting.

    Args:
        company_name : Nama perusahaan
        company_url  : Website perusahaan (opsional)
        context      : Konteks meeting, misal 'ground radar system'
        company_id   : ID Exhibitor di DB (untuk linking di DB)

    Returns:
        dict dengan keys: company_id, company_name, content_preview
    """
    emit({
        "type":    "deep_dive_started",
        "agent":   "CompanyIntelAgent",
        "company": company_name,
        "url":     company_url or "",
    })

    EXPR_PREFIX = (
        "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> "
        "(hanya di Thought, bukan di Action Input). Kemudian kerjakan:\n"
    )

    task_brief = Task(
        description=(
            EXPR_PREFIX +
            f"Buat rencana riset mendalam untuk perusahaan '{company_name}'. "
            f"Konteks: {context or 'umum'}. Jelaskan pendekatan riset dan sumber yang akan digunakan."
        ),
        expected_output="Rencana riset 3-5 poin yang jelas.",
        agent=master_agent,
    )

    task_intel = Task(
        description=(
            EXPR_PREFIX +
            f"Lakukan riset mendalam terhadap perusahaan: '{company_name}'. "
            f"Website: {company_url or 'cari sendiri'}. "
            f"Konteks meeting: {context or 'umum'}.\n\n"
            f"## Profil Perusahaan\n"
            f"Riset: lokasi HQ, ukuran (karyawan, revenue), tahun berdiri, kepemilikan/induk.\n\n"
            f"## Produk dan Solusi\n"
            f"Semua produk dan layanan yang ditawarkan, dengan spesifikasi teknis.\n\n"
            f"## Track Record dan Klien\n"
            f"Past performance, proyek pemerintah, klien utama, referensi.\n\n"
            f"## Reputasi dan Risiko\n"
            f"Berita negatif, sanksi, sengketa hukum jika ada. Confidence score.\n\n"
            f"## Benchmark Industri\n"
            f"Kompetitor utama di dunia, posisi pasar perusahaan ini, tren teknologi bidang ini.\n\n"
            f"## Prospek di Indonesia\n"
            f"Regulasi terkait, tantangan pasar, kompetitor lokal, peluang kerjasama.\n\n"
            f"## Pertanyaan Kritis untuk Meeting\n"
            f"Minimal 7 pertanyaan penting yang harus ditanyakan."
        ),
        expected_output=(
            "Laporan briefing lengkap dengan SEMUA section di atas terisi, "
            "minimum 1200 kata. Gunakan ## sebagai pemisah section."
        ),
        agent=company_intel_agent,
        context=[task_brief],
    )

    task_verify = Task(
        description=(
            EXPR_PREFIX +
            "Verifikasi semua fakta dalam laporan briefing: "
            "nama perusahaan, URL, produk, klaim reputasi, dan data benchmark. "
            "Cek domain perusahaan di VirusTotal jika tersedia. "
            "Berikan confidence score per seksi (High/Medium/Low).\n"
            "Tambahkan notasi [VERIFIED], [UNVERIFIED], atau [ESTIMATED] di setiap fakta kunci."
        ),
        expected_output=(
            "Laporan yang sama dengan annotasi verifikasi dan confidence score per seksi. "
            "Pertahankan semua section asli (## heading), tambah notasi verifikasi saja."
        ),
        agent=verification_agent,
        context=[task_intel],
    )

    task_review = Task(
        description=(
            EXPR_PREFIX +
            f"Buat ringkasan eksekutif untuk laporan riset '{company_name}'.\n"
            f"Struktur OUTPUT yang WAJIB:\n\n"
            f"## Ringkasan Eksekutif\n"
            f"[2-3 paragraf highlights terpenting]\n\n"
            f"## Relevansi untuk PT GSP\n"
            f"[Skor relevansi 1-10 + alasan spesifik]\n\n"
            f"## Risiko dan Perhatian\n"
            f"[Daftar risiko yang teridentifikasi]\n\n"
            f"## Rekomendasi Tindak Lanjut\n"
            f"[Langkah konkret yang disarankan]"
        ),
        expected_output=(
            "Ringkasan eksekutif dengan 4 section di atas. "
            "Singkat (max 600 kata) tapi actionable."
        ),
        agent=master_agent,
        context=[task_verify],
    )

    crew = Crew(
        agents=[master_agent, company_intel_agent, verification_agent],
        tasks=[task_brief, task_intel, task_verify, task_review],
        process=Process.sequential,
        verbose=True,
    )

    crew.kickoff()

    # ── Kumpulkan semua output ke sections dict ───────────────────────────────
    intel_raw  = str(task_intel.output.raw)  if task_intel.output  else ""
    verify_raw = str(task_verify.output.raw) if task_verify.output else ""
    review_raw = str(task_review.output.raw) if task_review.output else ""

    # Gabung intel + verifikasi + review sebagai sections
    sections: dict[str, str] = {}

    # Parse ## sections dari intel_raw
    _parse_sections_into(intel_raw,  sections)
    _parse_sections_into(verify_raw, sections)

    # Tambah ringkasan eksekutif dari task_review
    if review_raw:
        sections["Ringkasan Eksekutif & Rekomendasi"] = review_raw

    # Fallback: kalau tidak ada sections
    if not sections:
        sections["Laporan Intelijen"] = intel_raw or "Data tidak tersedia."

    # ── Simpan ke DB (CompanyProfile) ─────────────────────────────────────────
    saved_id = _save_to_db(
        company_name=company_name,
        company_url=company_url or "",
        sections=sections,
        company_id=company_id,
    )

    emit({
        "type":       "deep_dive_done",
        "agent":      "CompanyIntelAgent",
        "company":    company_name,
        "company_id": saved_id,
        "sections":   list(sections.keys()),
    })

    preview = (intel_raw or review_raw)[:300]
    return {
        "company_id":      saved_id,
        "company_name":    company_name,
        "content_preview": preview,
        "sections":        list(sections.keys()),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse_sections_into(text: str, sections: dict[str, str]) -> None:
    """Parse ## headings dari teks Markdown dan masukkan ke sections dict."""
    if not text:
        return
    current_title = "Umum"
    current_lines: list[str] = []

    for line in text.splitlines():
        if line.startswith("## "):
            if current_lines and any(l.strip() for l in current_lines):
                title = current_title.strip()
                if title not in sections:
                    sections[title] = "\n".join(current_lines).strip()
            current_title = line[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines and any(l.strip() for l in current_lines):
        title = current_title.strip()
        if title not in sections:
            sections[title] = "\n".join(current_lines).strip()


def _save_to_db(
    company_name: str,
    company_url: str,
    sections: dict[str, str],
    company_id: int | None,
) -> int | None:
    """Simpan hasil deep dive ke CompanyProfile. Return company_profile.id."""
    try:
        import json, hashlib
        from database.connection import get_db
        from database.models import CompanyProfile

        db   = get_db()
        full = json.dumps(sections, ensure_ascii=False)
        chash = hashlib.md5(full.encode()).hexdigest()

        # Cari existing profile (by company_name)
        existing = (
            db.query(CompanyProfile)
            .filter(CompanyProfile.company_name.ilike(f"%{company_name[:40]}%"))
            .first()
        )

        if existing:
            existing.profile_data    = sections          # type: ignore[assignment]
            existing.content_hash    = chash
            existing.status          = "reviewed"        # type: ignore[assignment]
            existing.website_url     = company_url or existing.website_url
            db.commit()
            return existing.id
        else:
            profile = CompanyProfile(
                company_name=company_name,
                website_url=company_url,
                profile_data=sections,
                content_hash=chash,
                status="reviewed",
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
            return profile.id
    except Exception as exc:
        print(f"[deep_dive] WARNING: gagal simpan ke DB: {exc}")
        return company_id


if __name__ == "__main__":
    result = run_deep_dive(
        company_name="Thales Group",
        company_url="https://www.thalesgroup.com",
        context="ground surveillance radar system",
    )
    print(result)
