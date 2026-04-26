"""
Crawl Mode System — konfigurasi kecepatan dan kedalaman agent.
"""
from enum import Enum
from dataclasses import dataclass


class CrawlMode(str, Enum):
    RENDAH   = "rendah"    # santai, hemat quota
    SEDANG   = "sedang"    # normal
    BERPIKIR = "berpikir"  # cepat, multi-timeline
    KRITIKAL = "kritikal"  # deep reasoning, multi-agent


@dataclass
class ModeConfig:
    delay_min: float        # detik jeda minimum antar aksi agent
    delay_max: float        # detik jeda maksimum (agent random antara min-max)
    max_exhibitors: int     # batas exhibitor per expo
    max_depth: int          # kedalaman crawl per entity
    deep_reasoning: bool    # wajib analisis relevansi GSP sebelum aksi
    spawn_sub_agents: bool  # izin spawn batch mini-crawler
    multi_timeline: bool    # search multi-periode waktu (now, -1yr, -2yr)


MODE_CONFIGS: dict[CrawlMode, ModeConfig] = {
    CrawlMode.RENDAH:   ModeConfig(delay_min=10, delay_max=30, max_exhibitors=5,
                                   max_depth=1, deep_reasoning=False,
                                   spawn_sub_agents=False, multi_timeline=False),
    CrawlMode.SEDANG:   ModeConfig(delay_min=3,  delay_max=8,  max_exhibitors=15,
                                   max_depth=2,  deep_reasoning=False,
                                   spawn_sub_agents=False, multi_timeline=False),
    CrawlMode.BERPIKIR: ModeConfig(delay_min=0,  delay_max=1,  max_exhibitors=30,
                                   max_depth=3,  deep_reasoning=False,
                                   spawn_sub_agents=False, multi_timeline=True),
    CrawlMode.KRITIKAL: ModeConfig(delay_min=0,  delay_max=0,  max_exhibitors=50,
                                   max_depth=5,  deep_reasoning=True,
                                   spawn_sub_agents=True, multi_timeline=True),
}


def get_mode_instruction(mode: CrawlMode) -> str:
    """Return natural language instruction untuk di-inject ke task description."""
    cfg = MODE_CONFIGS[mode]
    parts = []

    if cfg.delay_min > 0:
        parts.append(
            f"Setelah setiap aksi (search/crawl/save), WAJIB tunggu "
            f"{cfg.delay_min}-{cfg.delay_max} detik dengan memanggil tool 'Delay Action'."
        )
    else:
        parts.append("Jalankan setiap aksi tanpa jeda (mode cepat).")

    parts.append(f"Batasi maksimal {cfg.max_exhibitors} exhibitor per expo.")

    if cfg.multi_timeline:
        parts.append(
            "Gunakan tool 'Multi-Timeline Search' untuk mencari dari berbagai periode waktu "
            "(tahun ini, 1 tahun lalu, 2 tahun lalu)."
        )

    if cfg.deep_reasoning:
        parts.append(
            "SEBELUM setiap aksi pencarian, nyatakan secara eksplisit: "
            "(1) Apa yang sedang dicari, (2) Mengapa relevan ke PT GSP, "
            "(3) Bagaimana kaitannya dengan domain pertahanan/keamanan. "
            "Gunakan tool 'Get Current Date' untuk memastikan konteks temporal yang akurat."
        )

    if cfg.spawn_sub_agents:
        parts.append(
            "Untuk entity kompleks (perusahaan besar, konglomerat), delegasikan sub-entitas "
            "(anak perusahaan, mitra, lini produk) ke agent lain via manager."
        )

    return " ".join(parts)
