"""
Contact Form Tool — submit pesan via form kontak website menggunakan Playwright.

Dipakai sebagai fallback ketika email langsung tidak tersedia.
Playwright harus sudah ter-install: pip install playwright && playwright install chromium

Strategy:
  1. Buka URL website perusahaan
  2. Cari halaman contact/about
  3. Deteksi form dengan field: name, email, subject, message
  4. Isi dan submit
  5. Return hasil submit (success/error)
"""
from __future__ import annotations

import os
import re


# ── Link-sniffing patterns untuk contact page ──
_CONTACT_PATTERNS = [
    "/contact", "/contact-us", "/kontak", "/hubungi-kami",
    "/about/contact", "/about-us", "/reach-us",
]


def _find_contact_url(page, base_url: str) -> str | None:
    """Cari link ke halaman contact di halaman utama."""
    links = page.query_selector_all("a[href]")
    for link in links:
        href = (link.get_attribute("href") or "").lower()
        for pat in _CONTACT_PATTERNS:
            if pat in href:
                full = href if href.startswith("http") else base_url.rstrip("/") + "/" + href.lstrip("/")
                return full
    return None


def _fill_form(page, name: str, email_addr: str, subject: str, message: str) -> bool:
    """
    Coba isi form contact. Return True jika berhasil isi semua field utama.
    Deteksi by common field names: name, email, subject, message.
    """
    selectors = {
        "name":    ["input[name*='name' i]", "input[placeholder*='name' i]", "input[placeholder*='nama' i]"],
        "email":   ["input[type='email']", "input[name*='email' i]", "input[placeholder*='email' i]"],
        "subject": ["input[name*='subject' i]", "input[placeholder*='subject' i]", "input[name*='subj' i]"],
        "message": ["textarea[name*='message' i]", "textarea[placeholder*='message' i]",
                    "textarea[name*='pesan' i]", "textarea"],
    }
    values = {"name": name, "email": email_addr, "subject": subject, "message": message}
    filled = 0
    for field, sels in selectors.items():
        for sel in sels:
            el = page.query_selector(sel)
            if el and el.is_visible():
                el.fill(values[field])
                filled += 1
                break
    return filled >= 2  # minimal isi 2 field (email + message)


def submit_contact_form(
    website_url: str,
    sender_name: str,
    sender_email: str,
    subject: str,
    message: str,
    timeout_ms: int = 30_000,
) -> dict:
    """
    Navigasi ke website perusahaan, temukan form contact, isi dan submit.

    Args:
        website_url   : URL utama perusahaan, e.g. "https://thalesgroup.com"
        sender_name   : Nama pengirim, e.g. "Eka Novriandy - PT Gemilang Satria Perkasa"
        sender_email  : Email pengirim (perlu valid agar form lolos validasi)
        subject       : Perihal surat
        message       : Isi pesan (badan surat)
        timeout_ms    : Timeout per operasi (ms)

    Returns:
        {"success": True/False, "url_used": "...", "error": "..." (if failed)}
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {
            "success": False,
            "error": "Playwright tidak ter-install. Jalankan: pip install playwright && playwright install chromium",
        }

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            )
            page = context.new_page()
            page.set_default_timeout(timeout_ms)

            # 1. Buka halaman utama
            base_url = website_url.rstrip("/")
            page.goto(base_url, wait_until="domcontentloaded")

            # 2. Cari halaman contact
            contact_url = _find_contact_url(page, base_url)
            if contact_url:
                page.goto(contact_url, wait_until="domcontentloaded")
                url_used = contact_url
            else:
                url_used = base_url

            # 3. Isi form
            filled = _fill_form(page, sender_name, sender_email, subject, message)
            if not filled:
                browser.close()
                return {
                    "success": False,
                    "url_used": url_used,
                    "error": "Tidak dapat menemukan atau mengisi form contact di halaman ini.",
                }

            # 4. Cari tombol submit
            submit_selectors = [
                "button[type='submit']", "input[type='submit']",
                "button:has-text('Send')", "button:has-text('Submit')",
                "button:has-text('Kirim')", "button:has-text('Hubungi')",
            ]
            submitted = False
            for sel in submit_selectors:
                btn = page.query_selector(sel)
                if btn and btn.is_visible():
                    btn.click()
                    page.wait_for_timeout(3000)
                    submitted = True
                    break

            browser.close()

            if submitted:
                return {"success": True, "url_used": url_used}
            else:
                return {
                    "success": False,
                    "url_used": url_used,
                    "error": "Form terisi tapi tombol Submit tidak ditemukan.",
                }

    except Exception as e:
        return {"success": False, "error": f"Contact form error: {str(e)[:300]}"}
