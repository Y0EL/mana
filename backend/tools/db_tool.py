"""
DB Tool — CrewAI tool untuk agents berinteraksi dengan PostgreSQL.
Semua operasi save/query tersedia dalam satu tool dengan JSON input.
VT check wajib sebelum setiap operasi save yang melibatkan URL.
"""
import json
import os
import requests as req
from crewai.tools import tool
from urllib.parse import urlparse
from database.repositories import (
    domain_repo, expo_repo, exhibitor_repo,
    company_repo, correspondence_repo, proposal_repo, agent_log_repo,
)


def _get_agent() -> str:
    """Return current active agent role (deferred import to avoid circular)."""
    try:
        from api.ws_events import get_current_agent
        return get_current_agent()
    except Exception:
        return "Unknown"


def _now_str() -> str:
    from datetime import datetime
    return datetime.now().strftime("%H:%M:%S")


def _emit_entity(payload: dict):
    """Emit entity discovery event to frontend (fail silently)."""
    try:
        from tools._event_emitter import emit
        emit(payload)
    except Exception:
        pass


def _get_expo_name(expo_id) -> str:
    """Look up expo name by ID for entity event enrichment."""
    if not expo_id:
        return ""
    try:
        from database.connection import get_db as _gdb
        from database.models import Expo as _ExpoModel
        _db = _gdb()
        _expo = _db.query(_ExpoModel).filter(_ExpoModel.id == expo_id).first()
        return _expo.name if _expo else ""
    except Exception:
        return ""


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "")
    except Exception:
        return url


def _internal_vt_check(url: str) -> str:
    """
    Internal VT check (bukan @tool). Cek cache Postgres dulu, fallback ke VT API.
    Return: "safe", "suspicious", "malicious", atau "unknown" jika VT key tidak ada.
    """
    domain = _extract_domain(url)
    if not domain:
        return "unknown"

    cached = domain_repo.get_domain(domain)
    if cached and domain_repo.is_cache_valid(cached):
        return cached.vt_status.value

    vt_key = os.getenv("VIRUSTOTAL_API_KEY", "")
    if not vt_key:
        return "unknown"

    try:
        resp = req.get(
            f"https://www.virustotal.com/api/v3/domains/{domain}",
            headers={"x-apikey": vt_key}, timeout=15,
        )
        if resp.status_code == 404:
            return "unknown"
        resp.raise_for_status()
        attrs = resp.json().get("data", {}).get("attributes", {})
        stats = attrs.get("last_analysis_stats", {})
        vt_data = {
            "reputation": attrs.get("reputation", 0),
            "malicious":  stats.get("malicious", 0),
            "suspicious": stats.get("suspicious", 0),
            "harmless":   stats.get("harmless", 0),
        }
        obj = domain_repo.upsert_domain(domain, vt_data)
        return obj.vt_status.value
    except Exception:
        return "unknown"


@tool("DB Save Expo")
def db_save_expo(input_json: str) -> str:
    """
    Simpan data expo ke PostgreSQL dengan dedup otomatis.
    Input JSON: {"name": "...", "url": "...", "location": "...", "category": "...", "source": "..."}
    Output: konfirmasi simpan atau info duplikat.
    """
    data = json.loads(input_json)
    url  = data.get("url", "")
    if url:
        vt_status = _internal_vt_check(url)
        if vt_status == "malicious":
            return f"BLOCKED: Domain expo malicious, tidak disimpan. URL={url}"

    obj, new = expo_repo.save_expo(data)
    if new:
        _emit_entity({
            "type":        "entity_discovered",
            "entity_type": "expo",
            "name":        obj.name or "",
            "url":         obj.url or "",
            "location":    obj.location or "",
            "vt_status":   "unknown",
            "agent":       _get_agent(),
            "timestamp":   _now_str(),
        })
        return f"Expo disimpan: ID={obj.id} | {obj.name}"
    return f"Expo sudah ada (duplicate): ID={obj.id} | {obj.name}"


@tool("DB Save Exhibitor")
def db_save_exhibitor(input_json: str) -> str:
    """
    Simpan data exhibitor/perusahaan ke PostgreSQL dengan dedup otomatis.
    Input JSON: {"company_name": "...", "website_url": "...", "expo_id": 1, "products_summary": "..."}
    Output: konfirmasi simpan atau info duplikat. BLOCKED jika domain malicious.
    """
    data = json.loads(input_json)
    url  = data.get("website_url", "")
    if url:
        vt_status = _internal_vt_check(url)
        if vt_status == "malicious":
            return f"BLOCKED: Domain exhibitor malicious, tidak disimpan. URL={url}"

    obj, new = exhibitor_repo.save_exhibitor(data)
    if new:
        _emit_entity({
            "type":        "entity_discovered",
            "entity_type": "company",
            "name":        obj.company_name or "",
            "url":         obj.website_url or "",
            "expo":        _get_expo_name(obj.expo_id),
            "vt_status":   "unknown",
            "agent":       _get_agent(),
            "timestamp":   _now_str(),
        })
        return f"Exhibitor disimpan: ID={obj.id} | {obj.company_name}"
    return f"Exhibitor sudah ada (duplicate): ID={obj.id} | {obj.company_name}"


@tool("DB Save Company Profile")
def db_save_company(input_json: str) -> str:
    """
    Simpan profil perusahaan hasil deep dive ke PostgreSQL.
    Input JSON: {"company_name": "...", "website_url": "...", "profile_data": {}, "indonesia_prospect": "..."}
    Output: konfirmasi simpan atau update jika sudah ada. BLOCKED jika domain malicious.
    """
    data = json.loads(input_json)
    url  = data.get("website_url", "")
    if url:
        vt_status = _internal_vt_check(url)
        if vt_status == "malicious":
            return f"BLOCKED: Domain perusahaan malicious, tidak disimpan. URL={url}"

    obj, new = company_repo.save_company(data)
    if new:
        _emit_entity({
            "type":        "entity_discovered",
            "entity_type": "company",
            "name":        obj.company_name or "",
            "url":         obj.website_url or "",
            "expo":        "",
            "vt_status":   "unknown",
            "agent":       _get_agent(),
            "timestamp":   _now_str(),
        })
        return f"Company profile disimpan: ID={obj.id} | {obj.company_name}"
    return f"Company profile diupdate: ID={obj.id} | {obj.company_name}"


@tool("DB Save Correspondence Draft")
def db_save_correspondence(input_json: str) -> str:
    """
    Simpan draft email/surat ke PostgreSQL dengan dedup otomatis.
    Input JSON: {"company_id": 1, "type": "inquiry", "subject": "...", "body": "..."}
    Output: konfirmasi simpan atau info duplikat.
    """
    data     = json.loads(input_json)
    obj, new = correspondence_repo.save_draft(data)
    if new:
        return f"Draft disimpan: ID={obj.id} | Subject: {obj.subject}"
    return f"Draft sudah ada (duplicate): ID={obj.id}"


@tool("DB Save Proposal")
def db_save_proposal(input_json: str) -> str:
    """
    Simpan draft proposal ke PostgreSQL. Versi otomatis bertambah jika konten berbeda.
    Input JSON: {"client_name": "...", "opportunity": "...", "solution_domain": "...", "content": "..."}
    Output: konfirmasi simpan dengan nomor versi.
    """
    data     = json.loads(input_json)
    obj, new = proposal_repo.save_proposal(data)
    if new:
        return f"Proposal disimpan: ID={obj.id} | {obj.client_name} | v{obj.version}"
    return f"Proposal sama sudah ada: ID={obj.id} | v{obj.version}"


@tool("DB Log Agent Action")
def db_log_action(input_json: str) -> str:
    """
    Catat aktivitas agent ke audit log PostgreSQL.
    Input JSON: {"agent": "...", "workflow": "...", "task": "...", "input": "...", "output": "...", "model": "..."}
    Output: konfirmasi log tersimpan dengan timestamp.
    """
    data = json.loads(input_json)
    obj  = agent_log_repo.log_action(
        agent_name  = data.get("agent", "unknown"),
        workflow    = data.get("workflow", ""),
        task        = data.get("task", ""),
        input_text  = data.get("input", ""),
        output_text = data.get("output", ""),
        model       = data.get("model", ""),
    )
    return f"Log tersimpan: ID={obj.id} | Agent={obj.agent_name} | {obj.created_at}"


@tool("DB Check Domain Safety")
def db_check_domain(url: str) -> str:
    """
    Cek keamanan domain dari URL: gunakan cache PostgreSQL dulu,
    jika tidak ada atau expired (>7 hari) baru hit VirusTotal dan simpan hasilnya.
    Input: URL lengkap atau nama domain.
    Output: status domain (safe/suspicious/malicious) beserta skor.
    """
    import requests as req
    import os
    from database.repositories import domain_repo
    from datetime import datetime

    domain = _extract_domain(url)
    if not domain:
        return f"Tidak dapat mengekstrak domain dari: {url}"

    cached = domain_repo.get_domain(domain)
    if cached and domain_repo.is_cache_valid(cached):
        _emit_entity({
            "type":      "domain_checked",
            "domain":    domain,
            "vt_status": cached.vt_status.value,
            "agent":     _get_agent(),
            "timestamp": _now_str(),
        })
        return (
            f"[CACHED] Domain: {domain}\n"
            f"Status: {cached.vt_status.value}\n"
            f"Malicious: {cached.vt_malicious} | Reputation: {cached.vt_reputation}\n"
            f"Checked at: {cached.checked_at}"
        )

    vt_key = os.getenv("VIRUSTOTAL_API_KEY", "")
    if not vt_key:
        return f"VIRUSTOTAL_API_KEY tidak ada, skip VT check untuk: {domain}"

    try:
        resp = req.get(
            f"https://www.virustotal.com/api/v3/domains/{domain}",
            headers={"x-apikey": vt_key}, timeout=15
        )
        if resp.status_code == 404:
            return f"Domain tidak ditemukan di VirusTotal: {domain}"
        resp.raise_for_status()
        attrs = resp.json().get("data", {}).get("attributes", {})
        stats = attrs.get("last_analysis_stats", {})
        vt_data = {
            "reputation": attrs.get("reputation", 0),
            "malicious":  stats.get("malicious", 0),
            "suspicious": stats.get("suspicious", 0),
            "harmless":   stats.get("harmless", 0),
        }
        obj = domain_repo.upsert_domain(domain, vt_data)
        _emit_entity({
            "type":      "domain_checked",
            "domain":    domain,
            "vt_status": obj.vt_status.value,
            "agent":     _get_agent(),
            "timestamp": _now_str(),
        })
        return (
            f"[FRESH VT] Domain: {domain}\n"
            f"Status: {obj.vt_status.value}\n"
            f"Malicious: {obj.vt_malicious} | Reputation: {obj.vt_reputation}\n"
            f"Safe to crawl: {obj.vt_status.value == 'safe'}"
        )
    except Exception as e:
        return f"VT check gagal untuk {domain}: {str(e)[:100]}"


@tool("DB Query Exhibitors")
def db_query_exhibitors(expo_name: str) -> str:
    """
    Ambil daftar exhibitor dari database berdasarkan nama expo atau semua exhibitor terbaru.
    Input: nama expo (contoh: "DSEI 2025") atau "all" untuk semua exhibitor terbaru.
    Output: daftar exhibitor dengan nama perusahaan, URL, dan produk.
    """
    from database.connection import get_db
    from database.models import Exhibitor, Expo

    db = get_db()

    if expo_name.strip().lower() == "all":
        rows = db.query(Exhibitor).order_by(Exhibitor.created_at.desc()).limit(100).all()
    else:
        expo = db.query(Expo).filter(
            Expo.name.ilike(f"%{expo_name.strip()}%")
        ).first()
        if not expo:
            return f"Tidak ada expo ditemukan dengan nama: {expo_name}"
        rows = db.query(Exhibitor).filter(Exhibitor.expo_id == expo.id).all()

    if not rows:
        return f"Tidak ada exhibitor ditemukan untuk: {expo_name}"

    lines = [f"[{r.id}] {r.company_name} | {r.website_url or '-'} | {(r.products_summary or '')[:100]}"
             for r in rows]
    return f"{len(rows)} exhibitor ditemukan:\n" + "\n".join(lines)


@tool("DB Query Expos")
def db_query_expos(category: str) -> str:
    """
    Ambil daftar expo dari database berdasarkan kategori.
    Input: kategori (misal: 'cyber security', 'defense', 'surveillance')
    Output: daftar expo yang tersimpan di database.
    """
    expos = expo_repo.list_expos(category=category, limit=20)
    if not expos:
        return f"Tidak ada expo ditemukan untuk kategori: {category}"
    return "\n".join([f"[{e.id}] {e.name} | {e.location} | {e.url}" for e in expos])


if __name__ == "__main__":
    import json
    payload = json.dumps({
        "name": "Test Expo", "url": "https://testexpo.com",
        "location": "Jakarta", "category": "cyber security", "source": "test"
    })
    print(db_save_expo.run(payload))
    print(db_query_expos.run("cyber security"))
