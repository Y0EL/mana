import hashlib
from datetime import datetime
from database.connection import get_db
from database.models import Proposal, ProposalStatus


def _hash_content(content: str) -> str:
    return hashlib.sha256(content.strip().encode()).hexdigest()


def save_proposal(data: dict) -> tuple[Proposal, bool]:
    content_hash = _hash_content(data["content"])
    db           = get_db()
    existing     = db.query(Proposal).filter(Proposal.content_hash == content_hash).first()
    if existing:
        return existing, False

    last = db.query(Proposal).filter(
        Proposal.client_name == data["client_name"],
        Proposal.opportunity == data["opportunity"],
    ).order_by(Proposal.version.desc()).first()
    version = (last.version + 1) if last else 1

    obj = Proposal(
        client_name     = data["client_name"],
        opportunity     = data["opportunity"],
        solution_domain = data.get("solution_domain", ""),
        content         = data["content"],
        status          = ProposalStatus.draft,
        version         = version,
        content_hash    = content_hash,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj, True


def get_latest_proposal(client_name: str, opportunity: str) -> Proposal | None:
    db = get_db()
    return db.query(Proposal).filter(
        Proposal.client_name == client_name,
        Proposal.opportunity == opportunity,
    ).order_by(Proposal.version.desc()).first()
