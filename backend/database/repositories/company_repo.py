import hashlib
from datetime import datetime
from database.connection import get_db
from database.models import CompanyProfile, ProfileStatus


def _hash_company(company_name: str, website_url: str) -> str:
    key = f"{company_name.strip().lower()}|{(website_url or '').strip().lower()}"
    return hashlib.sha256(key.encode()).hexdigest()


def save_company(data: dict) -> tuple[CompanyProfile, bool]:
    content_hash = _hash_company(data["company_name"], data.get("website_url", ""))
    db           = get_db()
    existing     = db.query(CompanyProfile).filter(CompanyProfile.content_hash == content_hash).first()
    if existing:
        existing.profile_data       = data.get("profile_data", existing.profile_data)
        existing.industry_benchmark = data.get("industry_benchmark", existing.industry_benchmark)
        existing.indonesia_prospect = data.get("indonesia_prospect", existing.indonesia_prospect)
        existing.updated_at         = datetime.utcnow()
        db.commit()
        return existing, False

    obj = CompanyProfile(
        company_name       = data["company_name"],
        website_url        = data.get("website_url"),
        domain_id          = data.get("domain_id"),
        profile_data       = data.get("profile_data"),
        industry_benchmark = data.get("industry_benchmark"),
        indonesia_prospect = data.get("indonesia_prospect"),
        status             = ProfileStatus.draft,
        content_hash       = content_hash,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj, True


def get_company(company_name: str) -> CompanyProfile | None:
    db = get_db()
    return db.query(CompanyProfile).filter(
        CompanyProfile.company_name.ilike(f"%{company_name}%")
    ).first()
