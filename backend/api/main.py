"""
FastAPI App — REST + WebSocket server untuk GSP Agentic AI demo.
Run: uvicorn api.main:app --reload --port 8000
"""
import threading
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from api.ws_events import register, attach_crewai_hooks, redis_event_bridge

app = FastAPI(title="GSP Agentic AI", version="1.0")


@app.on_event("startup")
async def _startup():
    import asyncio
    asyncio.create_task(redis_event_bridge())
    # 1. Create any missing tables (safe: SQLAlchemy uses IF NOT EXISTS)
    try:
        from database.connection import engine, Base
        import database.models  # noqa: F401 — register all models
        Base.metadata.create_all(bind=engine)
        print("[startup] create_all OK")
    except Exception as exc:
        print(f"[startup] WARNING create_all: {exc}")
    # 2. Run safe column-level migrations (ALTER TABLE IF NOT EXISTS)
    try:
        from database.migrations import apply_migrations
        results = apply_migrations()
        print("[migrations]", results)
    except Exception as exc:
        print(f"[migrations] WARNING: {exc}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "GSP Agentic AI"}


@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    """WebSocket endpoint — stream semua CrewAI agent events ke frontend."""
    await register(websocket)


@app.post("/run/workflow-one")
def run_workflow_one(domain: str = "cyber security defense surveillance", mode: str = "sedang"):
    """Trigger Workflow I di background thread, events di-stream via WebSocket."""
    attach_crewai_hooks()

    def _run():
        from workflows.workflow_expo_intel import run_expo_intel
        run_expo_intel(domain, mode=mode)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return {"status": "started", "domain": domain, "mode": mode}


@app.get("/data/entities")
def get_entities():
    """Return all expos + exhibitors from DB as normalised entity list (page-refresh recovery)."""
    from database.connection import get_db
    from database.models import Expo, Exhibitor, CompanyProfile
    from urllib.parse import urlparse

    db = get_db()
    entities = []

    # Domain VT status cache
    domain_status: dict = {}
    try:
        from database.models import Domain
        for d in db.query(Domain).all():
            domain_status[d.domain] = d.vt_status.value if d.vt_status else "unknown"
    except Exception:
        pass

    def _vt_for(url: str) -> str:
        try:
            dom = urlparse(url).netloc.replace("www.", "")
            return domain_status.get(dom, "unknown")
        except Exception:
            return "unknown"

    expos = db.query(Expo).order_by(Expo.created_at.desc()).limit(100).all()
    expo_id_to_name = {}
    for e in expos:
        expo_id_to_name[e.id] = e.name
        entities.append({
            "id":          f"{e.name}_expo",
            "entity_type": "expo",
            "name":        e.name or "",
            "url":         e.url or "",
            "location":    e.location or "",
            "vt_status":   _vt_for(e.url or ""),
            "agent":       "restored",
            "timestamp":   str(e.created_at)[:19] if e.created_at else "",
        })

    exhibitors = db.query(Exhibitor).order_by(Exhibitor.created_at.desc()).limit(300).all()
    for ex in exhibitors:
        entities.append({
            "id":          f"{ex.company_name}_company",
            "entity_type": "company",
            "name":        ex.company_name or "",
            "url":         ex.website_url or "",
            "expo":        expo_id_to_name.get(ex.expo_id, ""),
            "vt_status":   _vt_for(ex.website_url or ""),
            "agent":       "restored",
            "timestamp":   str(ex.created_at)[:19] if ex.created_at else "",
        })

    companies = db.query(CompanyProfile).order_by(CompanyProfile.created_at.desc()).limit(100).all()
    existing_names = {e["name"] for e in entities}
    for c in companies:
        if c.company_name not in existing_names:
            entities.append({
                "id":          f"{c.company_name}_company",
                "entity_type": "company",
                "name":        c.company_name or "",
                "url":         c.website_url or "",
                "expo":        "",
                "vt_status":   _vt_for(c.website_url or ""),
                "agent":       "restored",
                "timestamp":   str(c.created_at)[:19] if c.created_at else "",
            })

    return entities


@app.get("/data/entity-detail")
def get_entity_detail(name: str, entity_type: str = "company"):
    """
    Return extended DB details for a single entity (products, description, expo name, etc.).
    Called by EntityDetail.jsx when user clicks an entity node.
    """
    from database.connection import get_db
    from database.models import Expo, Exhibitor, CompanyProfile

    db     = get_db()
    result = {}

    if entity_type == "expo":
        row = (
            db.query(Expo)
            .filter(Expo.name.ilike(f"%{name[:30]}%"))
            .order_by(Expo.created_at.desc())
            .first()
        )
        if row:
            company_count = db.query(Exhibitor).filter(Exhibitor.expo_id == row.id).count()
            result = {
                "description":   getattr(row, "description",  "") or "",
                "location":      getattr(row, "location",     "") or "",
                "date":          str(getattr(row, "event_date", "") or ""),
                "company_count": company_count,
            }
    else:
        # Try Exhibitor table first
        row = (
            db.query(Exhibitor)
            .filter(Exhibitor.company_name.ilike(f"%{name[:30]}%"))
            .order_by(Exhibitor.created_at.desc())
            .first()
        )
        if row:
            expo_name = ""
            if getattr(row, "expo_id", None):
                expo = db.query(Expo).filter(Expo.id == row.expo_id).first()
                if expo:
                    expo_name = expo.name or ""
            result = {
                "products_summary": getattr(row, "products_summary", "") or "",
                "description":      getattr(row, "description",      "") or "",
                "expo_name":        expo_name,
            }
        else:
            # Try CompanyProfile
            row = (
                db.query(CompanyProfile)
                .filter(CompanyProfile.company_name.ilike(f"%{name[:30]}%"))
                .order_by(CompanyProfile.created_at.desc())
                .first()
            )
            if row:
                result = {
                    "products_summary": getattr(row, "products_summary", "") or "",
                    "description":      getattr(row, "description",      "") or "",
                    "expo_name":        "",
                }

    return result


@app.get("/data/stats")
def get_stats():
    """Live counts for StatsBar + Documents panel."""
    from database.connection import get_db
    from database.models import Expo, Exhibitor, CompanyProfile

    db = get_db()
    stats = {
        "expos":              db.query(Expo).count(),
        "companies":          db.query(Exhibitor).count() + db.query(CompanyProfile).count(),
        "domains_safe":       0,
        "domains_suspicious": 0,
        "domains_malicious":  0,
        "correspondence_total": 0,
        "proposals_total":      0,
    }
    try:
        from database.models import Domain
        stats["domains_safe"]       = db.query(Domain).filter(Domain.vt_status == "safe").count()
        stats["domains_suspicious"] = db.query(Domain).filter(Domain.vt_status == "suspicious").count()
        stats["domains_malicious"]  = db.query(Domain).filter(Domain.vt_status == "malicious").count()
    except Exception:
        pass
    try:
        from database.models import Correspondence, Proposal
        stats["correspondence_total"] = db.query(Correspondence).count()
        stats["proposals_total"]      = db.query(Proposal).count()
    except Exception:
        pass
    return stats


@app.post("/run/full")
def run_full(domain: str = "cyber security defense surveillance", mode: str = "sedang"):
    """Trigger Full Workflow di background thread."""
    attach_crewai_hooks()

    def _run():
        from workflows.workflow_full import run_full_workflow
        run_full_workflow(domain=domain, mode=mode, test_mode=True)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return {"status": "started", "domain": domain, "mode": mode}


# ══════════════════════════════════════════════════════════════════
#  SEGMENT 2 — CORRESPONDENCE ENDPOINTS
# ══════════════════════════════════════════════════════════════════

@app.post("/run/correspondence")
def run_correspondence_endpoint(exhibitor_id: int):
    """
    Trigger workflow korespondensi untuk satu exhibitor.
    Agent generate 2 draft email (body_a + body_b). TIDAK membuat PDF.
    Real-time events di-stream via WebSocket.
    """
    attach_crewai_hooks()

    def _run():
        from workflows.workflow_correspondence import run_correspondence
        run_correspondence(exhibitor_id=exhibitor_id)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return {"status": "started", "exhibitor_id": exhibitor_id}


@app.get("/data/correspondence")
def get_correspondence(status: str = ""):
    """
    Daftar semua correspondence drafts untuk Draft Board.
    Response include preview kedua draft (body_a + body_b).
    Status filter: draft | pending_review | sent | replied | closed
    """
    from database.repositories import correspondence_repo

    items = correspondence_repo.list_all(status=status or None)

    def _preview(text: str | None, n: int = 150) -> str:
        if not text:
            return ""
        t = text.strip()
        return t[:n] + "..." if len(t) > n else t

    return [
        {
            "id":               c.id,
            "company_id":       c.company_id,
            "recipient_org":    c.recipient_org or "",
            "subject":          c.subject or "",
            "status":           c.status.value if c.status else "draft",
            "ref_no":           c.ref_no or "",
            "selected_variant": c.selected_variant or "a",
            # Draft content (full text untuk Draft Board preview)
            "body_a":           c.body_a or c.body or "",
            "body_b":           c.body_b or "",
            "body_a_preview":   _preview(c.body_a or c.body),
            "body_b_preview":   _preview(c.body_b),
            "has_draft_b":      bool(c.body_b),
            "created_at":       str(c.created_at)[:19] if c.created_at else "",
            "sent_at":          str(c.sent_at)[:19] if c.sent_at else "",
            "replied_at":       str(c.replied_at)[:19] if c.replied_at else "",
        }
        for c in items
    ]


@app.post("/data/correspondence/{corr_id}/select")
def select_correspondence_variant(corr_id: int, variant: str):
    """
    User memilih Draft A atau Draft B.
    variant = 'a' atau 'b'
    Body aktif (yang akan dikirim) di-set sesuai pilihan.
    """
    from database.repositories import correspondence_repo
    from fastapi import HTTPException

    obj = correspondence_repo.select_variant(corr_id, variant)
    if not obj:
        raise HTTPException(
            status_code=400,
            detail=f"Variant tidak valid atau correspondence tidak ditemukan. Variant harus 'a' atau 'b'."
        )
    return {
        "id":               obj.id,
        "selected_variant": obj.selected_variant,
        "subject":          obj.subject,
        "body_active":      obj.body,
    }


@app.post("/data/correspondence/{corr_id}/send")
def send_correspondence(corr_id: int, to_email: str = ""):
    """
    Kirim email. Body yang dikirim = draft yang sudah dipilih user (body aktif).
    Jika to_email disediakan: kirim via SMTP.
    Jika tidak: coba submit via contact form di website perusahaan.
    """
    from database.repositories import correspondence_repo
    from database.models import Exhibitor
    from database.connection import get_db

    corr = correspondence_repo.get_by_id(corr_id)
    if not corr:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Correspondence ID {corr_id} tidak ditemukan.")

    result: dict = {}

    if to_email:
        from tools.email_tool import send_email
        result = send_email(
            to_email=to_email,
            subject=corr.subject or "",
            body=corr.body or "",   # body = draft yang sudah dipilih
        )
    else:
        db        = get_db()
        exhibitor = db.query(Exhibitor).filter(Exhibitor.id == corr.company_id).first()
        website   = getattr(exhibitor, "website_url", "") or "" if exhibitor else ""

        if not website:
            return {"success": False, "error": "Tidak ada to_email maupun website URL."}

        import os
        from tools.contact_form_tool import submit_contact_form
        result = submit_contact_form(
            website_url=website,
            sender_name="PT Gemilang Satria Perkasa",
            sender_email=os.getenv("SMTP_USER", ""),
            subject=corr.subject or "",
            message=corr.body or "",
        )

    if result.get("success"):
        correspondence_repo.mark_sent(corr_id)
        from tools._event_emitter import emit
        emit({"type": "correspondence_sent", "id": corr_id, "to": to_email or "contact_form"})

    return result


@app.put("/data/correspondence/{corr_id}/status")
def update_correspondence_status(corr_id: int, status: str):
    """
    Update status manual. Jika status='replied' → auto-trigger deep dive.
    Status valid: draft | pending_review | sent | replied | closed
    """
    from database.repositories import correspondence_repo

    obj = correspondence_repo.update_status(corr_id, status)
    if not obj:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Correspondence ID {corr_id} tidak ditemukan atau status tidak valid.")

    # Jika ditandai 'replied' → trigger deep dive otomatis
    if status == "replied" and obj.company_id:
        from tools._event_emitter import emit
        emit({"type": "correspondence_replied", "id": corr_id, "company_id": obj.company_id})

        def _trigger_deep_dive():
            try:
                from database.connection import get_db as _gdb
                from database.models import Exhibitor as _Ex
                _db  = _gdb()
                _ex  = _db.query(_Ex).filter(_Ex.id == obj.company_id).first()
                if _ex:
                    from workflows.workflow_deep_dive import run_deep_dive
                    run_deep_dive(
                        company_name=_ex.company_name or "",
                        company_url=_ex.website_url or "",
                        context="procurement for ATLAS-BNPT platform",
                    )
            except Exception as exc:
                print(f"[deep_dive auto-trigger] {exc}")

        thread = threading.Thread(target=_trigger_deep_dive, daemon=True)
        thread.start()

    return {"id": corr_id, "status": obj.status.value}


@app.get("/data/correspondence/{corr_id}/download")
def download_correspondence_pdf(corr_id: int):
    """
    Generate PDF surat resmi GSP untuk correspondence ini dan langsung serve ke browser.
    PDF di-generate on-the-fly menggunakan pdf-lib (Node.js) via doc_generator_tool.
    """
    from database.repositories import correspondence_repo
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    import os

    corr = correspondence_repo.get_by_id(corr_id)
    if not corr:
        raise HTTPException(status_code=404, detail="Correspondence tidak ditemukan.")

    # Pakai body yang sudah dipilih user (body = body aktif)
    body_text = corr.body or corr.body_a or ""
    if not body_text:
        raise HTTPException(status_code=400, detail="Draft belum ada isinya.")

    # Nama penerima dari recipient_org atau company_id lookup
    recipient_name = "Yth. Pimpinan"
    recipient_org  = corr.recipient_org or "Perusahaan"
    if corr.company_id:
        try:
            from database.connection import get_db
            from database.models import Exhibitor
            db  = get_db()
            ex  = db.query(Exhibitor).filter(Exhibitor.id == corr.company_id).first()
            if ex:
                recipient_org  = ex.company_name or recipient_org
                recipient_name = f"Yth. Pimpinan {ex.company_name}"
        except Exception:
            pass

    from tools.doc_generator_tool import generate_correspondence_pdf
    try:
        pdf_path = generate_correspondence_pdf(
            recipient_name=recipient_name,
            recipient_org=recipient_org,
            subject=corr.subject or "",
            body=body_text,
            ref_no=corr.ref_no or "",
            lampiran="-",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal generate PDF: {exc}")

    if not os.path.isfile(pdf_path):
        raise HTTPException(status_code=500, detail="PDF file tidak ditemukan setelah generate.")

    safe_name = (recipient_org or "surat")[:30].replace(" ", "_")
    filename  = f"Surat_GSP_{safe_name}_{corr_id}.pdf"
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=filename,
    )


@app.get("/data/correspondence/{corr_id}/detail")
def get_correspondence_detail(corr_id: int):
    """
    Ambil detail lengkap satu correspondence — termasuk full body_a dan body_b.
    Dipakai oleh Draft Board saat user buka satu item.
    """
    from database.repositories import correspondence_repo
    from fastapi import HTTPException

    corr = correspondence_repo.get_by_id(corr_id)
    if not corr:
        raise HTTPException(status_code=404, detail="Correspondence tidak ditemukan.")

    return {
        "id":               corr.id,
        "company_id":       corr.company_id,
        "recipient_org":    corr.recipient_org or "",
        "subject":          corr.subject or "",
        "ref_no":           corr.ref_no or "",
        "status":           corr.status.value if corr.status else "draft",
        "selected_variant": corr.selected_variant or "a",
        "body_a":           corr.body_a or corr.body or "",
        "body_b":           corr.body_b or "",
        "body_active":      corr.body or "",
        "has_draft_b":      bool(corr.body_b),
        "created_at":       str(corr.created_at)[:19] if corr.created_at else "",
        "sent_at":          str(corr.sent_at)[:19] if corr.sent_at else "",
        "replied_at":       str(corr.replied_at)[:19] if corr.replied_at else "",
    }


# ══════════════════════════════════════════════════════════════════
#  SEGMENT 3 — DEEP DIVE ENDPOINTS
# ══════════════════════════════════════════════════════════════════

@app.post("/run/deep-dive")
def run_deep_dive_endpoint(company_id: int):
    """
    Trigger deep dive riset manual untuk satu exhibitor/company.
    (Auto-trigger sudah ada via /data/correspondence/{id}/status saat status=replied)
    """
    from database.connection import get_db
    from database.models import Exhibitor, CompanyProfile

    db = get_db()
    company_name = ""
    company_url  = ""

    # Cari di Exhibitor dulu
    ex = db.query(Exhibitor).filter(Exhibitor.id == company_id).first()
    if ex:
        company_name = ex.company_name or ""
        company_url  = ex.website_url  or ""
    else:
        # Coba CompanyProfile
        cp = db.query(CompanyProfile).filter(CompanyProfile.id == company_id).first()
        if cp:
            company_name = cp.company_name or ""
            company_url  = cp.website_url  or ""

    if not company_name:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Company ID {company_id} tidak ditemukan.")

    attach_crewai_hooks()

    def _run():
        from workflows.workflow_deep_dive import run_deep_dive
        run_deep_dive(
            company_name=company_name,
            company_url=company_url,
            context="procurement intelligence for PT GSP",
            company_id=company_id,
        )

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return {"status": "started", "company_name": company_name}


@app.post("/data/company/{company_id}/generate-pdf")
def generate_company_report_pdf(company_id: int):
    """
    Generate PDF Intelligence Briefing untuk company dari konten DB (CompanyProfile).
    Panggil SETELAH deep dive selesai (deep_dive_done event).
    """
    from database.connection import get_db
    from database.models import CompanyProfile
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    import os

    db = get_db()
    profile = db.query(CompanyProfile).filter(CompanyProfile.id == company_id).first()

    if not profile:
        raise HTTPException(status_code=404, detail=f"CompanyProfile ID {company_id} tidak ditemukan.")

    sections = profile.profile_data or {}
    if not sections:
        raise HTTPException(status_code=400, detail="Profile belum punya konten (jalankan deep dive dulu).")

    # Pastikan sections berupa dict[str, str]
    if isinstance(sections, str):
        import json
        try:
            sections = json.loads(sections)
        except Exception:
            sections = {"Laporan Intelijen": sections}

    from tools.doc_generator_tool import generate_deepdive_pdf
    try:
        pdf_path = generate_deepdive_pdf(
            company_name=profile.company_name or f"Company_{company_id}",
            sections=sections,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal generate PDF: {exc}")

    if not os.path.isfile(pdf_path):
        raise HTTPException(status_code=500, detail="PDF tidak ditemukan setelah generate.")

    safe_name = (profile.company_name or "company")[:30].replace(" ", "_")
    filename  = f"DeepDive_{safe_name}.pdf"

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=filename,
    )


@app.get("/data/companies")
def list_companies():
    """Daftar CompanyProfile yang sudah punya hasil deep dive (untuk Documents panel)."""
    from database.connection import get_db
    from database.models import CompanyProfile

    db = get_db()
    profiles = db.query(CompanyProfile).order_by(CompanyProfile.updated_at.desc()).limit(100).all()

    return [
        {
            "id":           p.id,
            "company_name": p.company_name or "",
            "website_url":  p.website_url  or "",
            "status":       p.status.value if p.status else "draft",
            "has_content":  bool(p.profile_data),
            "sections":     list(p.profile_data.keys()) if isinstance(p.profile_data, dict) else [],
            "created_at":   str(p.created_at)[:19] if p.created_at else "",
            "updated_at":   str(p.updated_at)[:19] if p.updated_at else "",
        }
        for p in profiles
    ]


# ══════════════════════════════════════════════════════════════════
#  SEGMENT 4 — PROPOSAL ENDPOINTS
# ══════════════════════════════════════════════════════════════════

@app.post("/run/proposal")
def run_proposal_endpoint(
    client_name:           str,
    opportunity:           str,
    source_a:              str = "",
    source_b:              str = "",
    solution_domain:       str = "",
    requirements:          str = "",
    target_client_context: str = "",
):
    """
    Trigger Merging Proposal workflow.
    Agent riset source_a + source_b → synthesis → tulis 13 BAB → generate PDF + DOCX.
    Real-time progress via WebSocket (proposal_bab_done events).
    """
    attach_crewai_hooks()

    def _run():
        from workflows.workflow_proposal import run_proposal
        run_proposal(
            client_name=client_name,
            opportunity=opportunity,
            source_a=source_a,
            source_b=source_b,
            solution_domain=solution_domain,
            requirements=requirements,
            target_client_context=target_client_context,
        )

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return {
        "status":      "started",
        "client_name": client_name,
        "opportunity": opportunity,
    }


@app.get("/data/proposals")
def list_proposals():
    """Daftar semua proposal yang tersimpan di DB."""
    from database.connection import get_db
    from database.models import Proposal
    import os

    db        = get_db()
    proposals = db.query(Proposal).order_by(Proposal.created_at.desc()).limit(100).all()

    return [
        {
            "id":              p.id,
            "client_name":     p.client_name or "",
            "opportunity":     p.opportunity or "",
            "solution_domain": p.solution_domain or "",
            "status":          p.status.value if p.status else "draft",
            "version":         p.version or 1,
            "has_pdf":         bool(p.pdf_path  and os.path.isfile(str(p.pdf_path))),
            "has_docx":        bool(p.docx_path and os.path.isfile(str(p.docx_path))),
            "pdf_path":        str(p.pdf_path)  if p.pdf_path  else "",
            "docx_path":       str(p.docx_path) if p.docx_path else "",
            "created_at":      str(p.created_at)[:19] if p.created_at else "",
            "updated_at":      str(p.updated_at)[:19] if p.updated_at else "",
        }
        for p in proposals
    ]


@app.get("/data/proposals/{proposal_id}/download")
def download_proposal(proposal_id: int, format: str = "pdf"):
    """
    Download proposal PDF atau DOCX.
    ?format=pdf (default) atau ?format=docx
    Jika PDF tidak ada tapi DOCX ada → serve DOCX sebagai fallback.
    """
    from database.connection import get_db
    from database.models import Proposal
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    import os

    db       = get_db()
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail=f"Proposal ID {proposal_id} tidak ditemukan.")

    safe_client = (proposal.client_name or "client")[:20].replace(" ", "_")
    filename_base = f"Proposal_GSP_{safe_client}_{proposal_id}"

    if format.lower() == "docx":
        path = str(proposal.docx_path) if proposal.docx_path else ""
        if path and os.path.isfile(path):
            return FileResponse(
                path=path,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                filename=f"{filename_base}.docx",
            )
        raise HTTPException(status_code=404, detail="DOCX belum tersedia. Jalankan proposal workflow dulu.")

    # PDF (default)
    path = str(proposal.pdf_path) if proposal.pdf_path else ""
    if path and os.path.isfile(path):
        return FileResponse(
            path=path,
            media_type="application/pdf",
            filename=f"{filename_base}.pdf",
        )

    # Fallback ke DOCX jika PDF belum ada
    docx_path = str(proposal.docx_path) if proposal.docx_path else ""
    if docx_path and os.path.isfile(docx_path):
        return FileResponse(
            path=docx_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=f"{filename_base}.docx",
        )

    raise HTTPException(
        status_code=404,
        detail="File belum tersedia. Tunggu workflow selesai (WS event: proposal_complete)."
    )
