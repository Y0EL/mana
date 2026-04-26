import hashlib
from database.connection import get_db
from database.models import Expo


def _hash_url(url: str) -> str:
    return hashlib.sha256(url.strip().lower().encode()).hexdigest()


def get_expo_by_hash(url_hash: str) -> Expo | None:
    db = get_db()
    return db.query(Expo).filter(Expo.url_hash == url_hash).first()


def save_expo(data: dict) -> tuple[Expo, bool]:
    """Returns (expo, is_new). is_new=False means duplicate skipped."""
    url_hash = _hash_url(data["url"])
    existing = get_expo_by_hash(url_hash)
    if existing:
        return existing, False

    db  = get_db()
    obj = Expo(
        name       = data.get("name", ""),
        url        = data["url"],
        domain_id  = data.get("domain_id"),
        date_start = data.get("date_start"),
        date_end   = data.get("date_end"),
        location   = data.get("location"),
        category   = data.get("category"),
        url_hash   = url_hash,
        source     = data.get("source", "unknown"),
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj, True


def list_expos(category: str = None, limit: int = 50) -> list[Expo]:
    db = get_db()
    q  = db.query(Expo)
    if category:
        q = q.filter(Expo.category.ilike(f"%{category}%"))
    return q.order_by(Expo.created_at.desc()).limit(limit).all()
