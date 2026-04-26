"""
Utility Tools — alat bantu umum untuk agents.
"""
import time
from datetime import datetime
from crewai.tools import tool


@tool("Get Current Date")
def get_current_date(dummy: str = "") -> str:
    """
    Dapatkan tanggal dan waktu saat ini secara realtime.
    Gunakan untuk memastikan konteks temporal yang akurat dan menghindari training data cutoff.
    Input: abaikan (isi string kosong atau apapun).
    Output: tanggal, waktu, dan tahun saat ini.
    """
    now = datetime.now()
    return (
        f"Tanggal hari ini: {now.strftime('%Y-%m-%d')}\n"
        f"Waktu: {now.strftime('%H:%M:%S')}\n"
        f"Tahun saat ini: {now.year}\n"
        f"Bulan: {now.strftime('%B %Y')}"
    )


@tool("Delay Action")
def delay_action(seconds: str) -> str:
    """
    Tunggu sejumlah detik sebelum melanjutkan aksi berikutnya.
    Gunakan untuk mematuhi rate limit dan mode kecepatan yang ditetapkan.
    Input: jumlah detik sebagai string angka (contoh: "5" atau "15.5")
    Output: konfirmasi delay selesai.
    """
    try:
        secs = float(seconds.strip())
        if secs <= 0:
            return "Delay 0 detik — langsung lanjut."
        time.sleep(secs)
        return f"Delay {secs:.1f} detik selesai. Lanjutkan aksi berikutnya."
    except ValueError:
        return f"Input tidak valid: '{seconds}'. Harus berupa angka."
