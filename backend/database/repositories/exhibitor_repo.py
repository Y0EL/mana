import hashlib
from database.connection import get_db
from database.models import Exhibitor


def _hash_exhibitor(company_name: str, website_url: str) -> str:
    key = f"{company_name.strip().lower()}|{(website_url or '').strip().lower()}"
    return hashlib.sha256(key.encode()).hexdigest()


def save_exhibitor(data: dict) -> tuple[Exhibitor, bool]:
    content_hash = _hash_exhibitor(data["company_name"], data.get("website_url", ""))
    db           = get_db()
    existing     = db.query(Exhibitor).filter(Exhibitor.content_hash == content_hash).first()
    if existing:
        return existing, False

    obj = Exhibitor(
        expo_id          = data.get("expo_id"),
        company_name     = data["company_name"],
        website_url      = data.get("website_url"),
        domain_id        = data.get("domain_id"),
        products_summary = data.get("products_summary"),
        content_hash     = content_hash,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj, True


def list_exhibitors(expo_id: int = None) -> list[Exhibitor]:
    db = get_db()
    q  = db.query(Exhibitor)
    if expo_id:
        q = q.filter(Exhibitor.expo_id == expo_id)
    return q.order_by(Exhibitor.created_at.desc()).all()
