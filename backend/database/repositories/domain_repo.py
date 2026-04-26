import hashlib
from datetime import datetime, timedelta
from database.connection import get_db
from database.models import Domain, VTStatus


def get_domain(domain: str) -> Domain | None:
    db = get_db()
    return db.query(Domain).filter(Domain.domain == domain).first()


def is_cache_valid(domain_obj: Domain, ttl_days: int = 7) -> bool:
    if not domain_obj.checked_at:
        return False
    return datetime.utcnow() - domain_obj.checked_at < timedelta(days=ttl_days)


def upsert_domain(domain: str, vt_data: dict) -> Domain:
    db     = get_db()
    status = VTStatus.safe
    if vt_data.get("malicious", 0) > 0:
        status = VTStatus.malicious
    elif vt_data.get("suspicious", 0) > 2:
        status = VTStatus.suspicious

    obj = db.query(Domain).filter(Domain.domain == domain).first()
    if obj:
        obj.vt_reputation = vt_data.get("reputation", 0)
        obj.vt_malicious  = vt_data.get("malicious", 0)
        obj.vt_suspicious = vt_data.get("suspicious", 0)
        obj.vt_harmless   = vt_data.get("harmless", 0)
        obj.vt_status     = status
        obj.checked_at    = datetime.utcnow()
    else:
        obj = Domain(
            domain        = domain,
            vt_reputation = vt_data.get("reputation", 0),
            vt_malicious  = vt_data.get("malicious", 0),
            vt_suspicious = vt_data.get("suspicious", 0),
            vt_harmless   = vt_data.get("harmless", 0),
            vt_status     = status,
            checked_at    = datetime.utcnow(),
        )
        db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def is_safe(domain: str) -> bool:
    obj = get_domain(domain)
    if not obj:
        return False
    return obj.vt_status == VTStatus.safe
