"""
Workflow IV — Proposal Generation
Alur: Proposal Writer → Verification Agent → Output File
"""
import os
from crewai import Crew, Task, Process
from agents.master_agent import master_agent
from agents.proposal_writer_agent import proposal_writer_agent
from agents.verification_agent import verification_agent
from config.settings import OUTPUT_DIR


def run_proposal(
    client_name:     str,
    opportunity:     str,
    solution_domain: str,
    requirements:    str = "",
) -> str:
    """
    Generate proposal teknis & komersial.

    Args:
        client_name:     Nama klien/end-user
        opportunity:     Nama atau deskripsi singkat peluang
        solution_domain: Domain solusi, misal 'CCTV surveillance system'
        requirements:    Persyaratan spesifik (opsional)
    """

    EXPR_PREFIX = "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> (hanya di Thought, bukan di Action Input). Kemudian kerjakan:\n"

    task_write = Task(
        description=(
            EXPR_PREFIX +
            f"Buat proposal teknis dan komersial untuk:\n"
            f"- Klien: {client_name}\n"
            f"- Peluang: {opportunity}\n"
            f"- Domain Solusi: {solution_domain}\n"
            f"- Persyaratan: {requirements or 'sesuai best practice industri'}\n\n"
            f"Struktur proposal:\n"
            f"1. Executive Summary\n"
            f"2. Pemahaman Kebutuhan\n"
            f"3. Solusi yang Diusulkan\n"
            f"4. Spesifikasi Teknis\n"
            f"5. Bill of Quantity (BoQ)\n"
            f"6. Timeline Implementasi\n"
            f"7. Investasi & Harga\n"
            f"8. Profil PT GSP & Referensi\n\n"
            f"Gunakan knowledge base untuk data teknis dan harga referensi. "
            f"Jika konten terlalu panjang, kerjakan per bab dan simpan progress."
        ),
        expected_output=(
            "Proposal lengkap dalam format Markdown dengan semua bab terisi, "
            "BoQ dalam format tabel, dan harga dalam IDR."
        ),
        agent=proposal_writer_agent,
    )

    task_verify = Task(
        description=(
            EXPR_PREFIX +
            "Review dan verifikasi proposal yang telah dibuat:\n"
            "1. Cek konsistensi spesifikasi teknis\n"
            "2. Validasi kalkulasi BoQ dan harga\n"
            "3. Pastikan tidak ada klaim yang tidak berdasar\n"
            "4. Berikan catatan perbaikan jika diperlukan"
        ),
        expected_output=(
            "Proposal final yang telah diverifikasi dengan catatan QA. "
            "Jika ada perbaikan, sertakan versi yang sudah diperbaiki."
        ),
        agent=verification_agent,
        context=[task_write],
    )

    task_brief = Task(
        description=(
            EXPR_PREFIX +
            f"Buat brief proposal untuk klien '{client_name}', peluang: '{opportunity}'. "
            f"Tentukan: (1) angle utama proposal, (2) keunggulan PT GSP yang relevan, "
            f"(3) struktur yang direkomendasikan."
        ),
        expected_output="Brief proposal 1 halaman dengan angle, keunggulan, dan struktur yang clear.",
        agent=master_agent,
    )

    task_write.context = [task_brief]

    task_approve = Task(
        description=(
            EXPR_PREFIX +
            f"Review dan setujui proposal final untuk '{client_name}'. "
            f"Pastikan: konsisten dengan brief, tidak ada klaim berlebihan, "
            f"harga realistis, dan siap dikirim ke klien."
        ),
        expected_output="Persetujuan proposal dengan catatan final jika ada revisi kecil.",
        agent=master_agent,
        context=[task_verify],
    )

    crew = Crew(
        agents=[master_agent, proposal_writer_agent, verification_agent],
        tasks=[task_brief, task_write, task_verify, task_approve],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()

    output_path = os.path.join(OUTPUT_DIR, f"proposal_{client_name.replace(' ', '_')}.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(result))

    return f"Proposal tersimpan di: {output_path}\n\n{result}"


if __name__ == "__main__":
    result = run_proposal(
        client_name="Kementerian Pertahanan RI",
        opportunity="Pengadaan Sistem CCTV Integrated 2026",
        solution_domain="IP CCTV surveillance with AI analytics",
        requirements="Minimum 200 kamera, integrasi VMS, storage 90 hari",
    )
    print(result)
