"""
Workflow II — Pre-Meeting Company Deep Dive
Alur: Company Intel → Verification → Briefing Report
"""
from crewai import Crew, Task, Process
from agents.master_agent import master_agent
from agents.company_intel_agent import company_intel_agent
from agents.verification_agent import verification_agent


def run_deep_dive(company_name: str, company_url: str = "", context: str = "") -> str:
    """
    Jalankan deep dive riset untuk perusahaan yang akan di-meeting.

    Args:
        company_name: Nama perusahaan
        company_url:  Website perusahaan (opsional)
        context:      Konteks meeting, misal 'ground radar system'
    """
    EXPR_PREFIX = "Di Thought pertamamu, tulis <expr>ekspresi perasaanmu</expr> (hanya di Thought, bukan di Action Input). Kemudian kerjakan:\n"

    task_intel = Task(
        description=(
            EXPR_PREFIX +
            f"Lakukan riset mendalam terhadap perusahaan: '{company_name}'. "
            f"Website: {company_url or 'cari sendiri'}. "
            f"Konteks meeting: {context or 'umum'}.\n\n"
            f"Riset mencakup:\n"
            f"1. Profil perusahaan (lokasi, ukuran, tahun berdiri, kepemilikan)\n"
            f"2. Semua produk dan solusi yang ditawarkan\n"
            f"3. Track record, past performance, klien utama\n"
            f"4. Reputasi dan isu jika ada (berita negatif, sanksi, dll)\n"
            f"5. Benchmark industri: kompetitor utama di dunia, tren teknologi bidang ini\n"
            f"6. Prospek di Indonesia: regulasi, tantangan pasar, kompetitor lokal\n"
            f"7. Pertanyaan kritis yang harus ditanyakan dalam meeting"
        ),
        expected_output=(
            "Laporan briefing komprehensif dalam format terstruktur, "
            "minimum 1000 kata, dengan semua poin di atas tercakup."
        ),
        agent=company_intel_agent,
    )

    task_verify = Task(
        description=(
            EXPR_PREFIX +
            "Verifikasi semua fakta dalam laporan briefing: "
            "nama perusahaan, URL, produk, klaim reputasi, dan data benchmark. "
            "Cek domain perusahaan di VirusTotal. "
            "Berikan confidence score per seksi (High/Medium/Low)."
        ),
        expected_output=(
            "Laporan final dengan annotation verifikasi dan confidence score per seksi."
        ),
        agent=verification_agent,
        context=[task_intel],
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

    task_intel.context = [task_brief]

    task_review = Task(
        description=(
            EXPR_PREFIX +
            f"Review laporan riset tentang '{company_name}' dan buat ringkasan eksekutif. "
            f"Highlight: relevansi untuk PT GSP, risiko, dan rekomendasi tindak lanjut."
        ),
        expected_output="Ringkasan eksekutif 1 halaman dengan skor relevansi dan rekomendasi.",
        agent=master_agent,
        context=[task_verify],
    )

    crew = Crew(
        agents=[master_agent, company_intel_agent, verification_agent],
        tasks=[task_brief, task_intel, task_verify, task_review],
        process=Process.sequential,
        verbose=True,
    )

    return crew.kickoff()


if __name__ == "__main__":
    result = run_deep_dive(
        company_name="Thales Group",
        company_url="https://www.thalesgroup.com",
        context="ground surveillance radar system",
    )
    print(result)
