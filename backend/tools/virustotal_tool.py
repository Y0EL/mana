"""
VirusTotal Tool — intel domain, URL, dan IP.
Free API key: 4 request/menit, 500/hari.
Daftar di: https://www.virustotal.com/gui/my-apikey
"""
import os
import requests
from crewai.tools import tool
from config.settings import VIRUSTOTAL_API_KEY

VT_BASE = "https://www.virustotal.com/api/v3"


def _vt_headers() -> dict:
    return {"x-apikey": VIRUSTOTAL_API_KEY}


@tool("VirusTotal Domain Lookup")
def vt_domain_lookup(domain: str) -> str:
    """
    Cek reputasi domain: malicious score, kategori, registrar, history.
    Input: nama domain (contoh: example.com).
    Output: laporan reputasi domain dari VirusTotal.
    """
    response = requests.get(f"{VT_BASE}/domains/{domain}", headers=_vt_headers(), timeout=15)
    if response.status_code == 404:
        return f"Domain tidak ditemukan di VirusTotal: {domain}"
    response.raise_for_status()

    data  = response.json().get("data", {}).get("attributes", {})
    stats = data.get("last_analysis_stats", {})
    return (
        f"Domain:      {domain}\n"
        f"Reputation:  {data.get('reputation', 'N/A')}\n"
        f"Malicious:   {stats.get('malicious', 0)}\n"
        f"Suspicious:  {stats.get('suspicious', 0)}\n"
        f"Harmless:    {stats.get('harmless', 0)}\n"
        f"Categories:  {data.get('categories', {})}\n"
        f"Registrar:   {data.get('registrar', 'N/A')}\n"
    )


@tool("VirusTotal URL Scan")
def vt_url_scan(url: str) -> str:
    """
    Scan URL untuk deteksi malware, phishing, atau konten berbahaya.
    Input: URL lengkap (contoh: https://example.com/page).
    Output: hasil scan URL dari VirusTotal.
    """
    import base64
    url_id   = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    response = requests.get(f"{VT_BASE}/urls/{url_id}", headers=_vt_headers(), timeout=15)
    if response.status_code == 404:
        return f"URL belum pernah di-scan: {url}"
    response.raise_for_status()

    data  = response.json().get("data", {}).get("attributes", {})
    stats = data.get("last_analysis_stats", {})
    return (
        f"URL:        {url}\n"
        f"Malicious:  {stats.get('malicious', 0)}\n"
        f"Suspicious: {stats.get('suspicious', 0)}\n"
        f"Harmless:   {stats.get('harmless', 0)}\n"
        f"Final URL:  {data.get('last_final_url', 'N/A')}\n"
    )


if __name__ == "__main__":
    print(vt_domain_lookup.run("google.com"))
