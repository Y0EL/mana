import hashlib
from database.connection import get_db
from database.models import Correspondence, CorrespondenceType, CorrespondenceStatus


def _hash_body(body: str) -> str:
    return hashlib.sha256(body.strip().encode()).hexdigest()


def save_draft(data: dict) -> tuple[Correspondence, bool]:
    content_hash = _hash_body(data["body"])
    db           = get_db()
    existing     = db.query(Correspondence).filter(Correspondence.content_hash == content_hash).first()
    if existing:
        return existing, False

    obj = Correspondence(
        company_id   = data.get("company_id"),
        type         = CorrespondenceType(data.get("type", "inquiry")),
        subject      = data.get("subject", ""),
        body         = data["body"],
        status       = CorrespondenceStatus.draft,
        content_hash = content_hash,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj, True


def list_drafts(status: str = "draft") -> list[Correspondence]:
    db = get_db()
    return db.query(Correspondence).filter(
        Correspondence.status == CorrespondenceStatus(status)
    ).order_by(Correspondence.created_at.desc()).all()
