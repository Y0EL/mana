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
    """Live counts for StatsBar."""
    from database.connection import get_db
    from database.models import Expo, Exhibitor, CompanyProfile

    db = get_db()
    stats = {
        "expos":              db.query(Expo).count(),
        "companies":          db.query(Exhibitor).count() + db.query(CompanyProfile).count(),
        "domains_safe":       0,
        "domains_suspicious": 0,
        "domains_malicious":  0,
    }
    try:
        from database.models import Domain
        stats["domains_safe"]       = db.query(Domain).filter(Domain.vt_status == "safe").count()
        stats["domains_suspicious"] = db.query(Domain).filter(Domain.vt_status == "suspicious").count()
        stats["domains_malicious"]  = db.query(Domain).filter(Domain.vt_status == "malicious").count()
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
