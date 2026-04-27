import hashlib
from datetime import datetime
from database.connection import get_db
from database.models import Correspondence, CorrespondenceType, CorrespondenceStatus


def _hash_body(body: str) -> str:
    return hashlib.sha256(body.strip().encode()).hexdigest()


def save_draft(data: dict) -> tuple[Correspondence, bool]:
    """
    Upsert correspondence. body = draft aktif (default = body_a jika ada).
    Jika hash sama sudah ada, update body_b jika belum terisi.
    """
    body         = data.get("body") or data.get("body_a") or ""
    content_hash = _hash_body(body)
    db           = get_db()
    existing     = db.query(Correspondence).filter(
        Correspondence.content_hash == content_hash
    ).first()

    if existing:
        changed = False
        for field in ("body_b", "subject", "ref_no", "recipient_org", "selected_variant"):
            val = data.get(field)
            if val and not getattr(existing, field, None):
                setattr(existing, field, val)
                changed = True
        if changed:
            db.commit()
            db.refresh(existing)
        return existing, False

    obj = Correspondence(
        company_id       = data.get("company_id"),
        type             = CorrespondenceType(data.get("type", "inquiry")),
        subject          = data.get("subject", ""),
        body             = body,
        body_a           = data.get("body_a", body),
        body_b           = data.get("body_b"),
        selected_variant = data.get("selected_variant", "a"),
        status           = CorrespondenceStatus.draft,
        content_hash     = content_hash,
        ref_no           = data.get("ref_no"),
        recipient_org    = data.get("recipient_org"),
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj, True


def get_by_id(corr_id: int) -> Correspondence | None:
    db = get_db()
    return db.query(Correspondence).filter(Correspondence.id == corr_id).first()


def list_all(status: str | None = None, limit: int = 100) -> list[Correspondence]:
    db = get_db()
    q  = db.query(Correspondence)
    if status:
        try:
            q = q.filter(Correspondence.status == CorrespondenceStatus(status))
        except ValueError:
            pass
    return q.order_by(Correspondence.created_at.desc()).limit(limit).all()


def select_variant(corr_id: int, variant: str) -> Correspondence | None:
    """
    User memilih draft A atau draft B.
    Variant = 'a' atau 'b'.
    body di-set ke body yang dipilih.
    """
    db  = get_db()
    obj = db.query(Correspondence).filter(Correspondence.id == corr_id).first()
    if not obj or variant not in ("a", "b"):
        return None
    obj.selected_variant = variant
    obj.body             = obj.body_a if variant == "a" else (obj.body_b or obj.body_a)
    db.commit()
    db.refresh(obj)
    return obj


def update_status(corr_id: int, status: str) -> Correspondence | None:
    db  = get_db()
    obj = db.query(Correspondence).filter(Correspondence.id == corr_id).first()
    if not obj:
        return None
    try:
        obj.status = CorrespondenceStatus(status)
    except ValueError:
        return None
    db.commit()
    db.refresh(obj)
    return obj


def mark_sent(corr_id: int) -> Correspondence | None:
    db  = get_db()
    obj = db.query(Correspondence).filter(Correspondence.id == corr_id).first()
    if not obj:
        return None
    obj.status  = CorrespondenceStatus.sent
    obj.sent_at = datetime.utcnow()
    db.commit()
    db.refresh(obj)
    return obj


def mark_replied(corr_id: int) -> Correspondence | None:
    db  = get_db()
    obj = db.query(Correspondence).filter(Correspondence.id == corr_id).first()
    if not obj:
        return None
    obj.status     = CorrespondenceStatus.replied
    obj.replied_at = datetime.utcnow()
    db.commit()
    db.refresh(obj)
    return obj


def list_drafts(status: str = "draft") -> list[Correspondence]:
    """Legacy alias."""
    return list_all(status=status)
