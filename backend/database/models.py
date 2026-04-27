from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float,
    ForeignKey, Enum as SAEnum, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from database.connection import Base
import enum


class VTStatus(str, enum.Enum):
    safe       = "safe"
    suspicious = "suspicious"
    malicious  = "malicious"
    unknown    = "unknown"


class CorrespondenceType(str, enum.Enum):
    inquiry         = "inquiry"
    follow_up       = "follow_up"
    reply           = "reply"
    meeting_request = "meeting_request"


class CorrespondenceStatus(str, enum.Enum):
    draft          = "draft"
    pending_review = "pending_review"
    sent           = "sent"
    replied        = "replied"
    closed         = "closed"


class ProfileStatus(str, enum.Enum):
    draft    = "draft"
    reviewed = "reviewed"
    final    = "final"


class ProposalStatus(str, enum.Enum):
    draft     = "draft"
    qa_review = "qa_review"
    final     = "final"
    sent      = "sent"


# ─────────────────────────────────────────────────────────────────────────────

class Domain(Base):
    __tablename__ = "domains"

    id             = Column(Integer, primary_key=True, index=True)
    domain         = Column(String(255), unique=True, nullable=False, index=True)
    vt_reputation  = Column(Integer, default=0)
    vt_malicious   = Column(Integer, default=0)
    vt_suspicious  = Column(Integer, default=0)
    vt_harmless    = Column(Integer, default=0)
    vt_status      = Column(SAEnum(VTStatus), default=VTStatus.unknown)
    checked_at     = Column(DateTime, nullable=True)
    created_at     = Column(DateTime, default=datetime.utcnow)

    expos       = relationship("Expo", back_populates="domain")
    exhibitors  = relationship("Exhibitor", back_populates="domain")
    companies   = relationship("CompanyProfile", back_populates="domain")


class Expo(Base):
    __tablename__ = "expos"
    __table_args__ = (UniqueConstraint("url_hash", name="uq_expo_url_hash"),)

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(500), nullable=False)
    url        = Column(Text, nullable=False)
    domain_id  = Column(Integer, ForeignKey("domains.id"), nullable=True)
    date_start = Column(String(100), nullable=True)
    date_end   = Column(String(100), nullable=True)
    location   = Column(String(500), nullable=True)
    category   = Column(String(200), nullable=True)
    url_hash   = Column(String(64), unique=True, nullable=False)
    source     = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    domain      = relationship("Domain", back_populates="expos")
    exhibitors  = relationship("Exhibitor", back_populates="expo")


class Exhibitor(Base):
    __tablename__ = "exhibitors"
    __table_args__ = (UniqueConstraint("content_hash", name="uq_exhibitor_hash"),)

    id               = Column(Integer, primary_key=True, index=True)
    expo_id          = Column(Integer, ForeignKey("expos.id"), nullable=True)
    company_name     = Column(String(500), nullable=False)
    website_url      = Column(Text, nullable=True)
    domain_id        = Column(Integer, ForeignKey("domains.id"), nullable=True)
    products_summary = Column(Text, nullable=True)
    content_hash     = Column(String(64), unique=True, nullable=False)
    created_at       = Column(DateTime, default=datetime.utcnow)

    expo             = relationship("Expo", back_populates="exhibitors")
    domain           = relationship("Domain", back_populates="exhibitors")
    correspondence   = relationship("Correspondence", back_populates="company")


class CompanyProfile(Base):
    __tablename__ = "company_profiles"
    __table_args__ = (UniqueConstraint("content_hash", name="uq_company_hash"),)

    id                   = Column(Integer, primary_key=True, index=True)
    company_name         = Column(String(500), nullable=False)
    website_url          = Column(Text, nullable=True)
    domain_id            = Column(Integer, ForeignKey("domains.id"), nullable=True)
    profile_data         = Column(JSONB, nullable=True)
    industry_benchmark   = Column(JSONB, nullable=True)
    indonesia_prospect   = Column(Text, nullable=True)
    status               = Column(SAEnum(ProfileStatus), default=ProfileStatus.draft)
    content_hash         = Column(String(64), unique=True, nullable=False)
    created_at           = Column(DateTime, default=datetime.utcnow)
    updated_at           = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    domain = relationship("Domain", back_populates="companies")


class Correspondence(Base):
    __tablename__ = "correspondence"
    __table_args__ = (UniqueConstraint("content_hash", name="uq_correspondence_hash"),)

    id               = Column(Integer, primary_key=True, index=True)
    company_id       = Column(Integer, ForeignKey("exhibitors.id"), nullable=True)
    type             = Column(SAEnum(CorrespondenceType), default=CorrespondenceType.inquiry)
    subject          = Column(String(500), nullable=True)
    # body = draft aktif (yang akan dikirim). body_a / body_b = 2 pilihan draft
    body             = Column(Text, nullable=False)
    body_a           = Column(Text, nullable=True)   # Draft A — pendekatan formal
    body_b           = Column(Text, nullable=True)   # Draft B — pendekatan value-driven
    selected_variant = Column(String(1), nullable=True)  # 'a' atau 'b'
    status           = Column(SAEnum(CorrespondenceStatus), default=CorrespondenceStatus.draft)
    content_hash     = Column(String(64), unique=True, nullable=False)
    ref_no           = Column(String(100), nullable=True)
    recipient_org    = Column(String(500), nullable=True)
    created_at       = Column(DateTime, default=datetime.utcnow)
    sent_at          = Column(DateTime, nullable=True)
    replied_at       = Column(DateTime, nullable=True)

    company = relationship("Exhibitor", back_populates="correspondence")


class Proposal(Base):
    __tablename__ = "proposals"
    __table_args__ = (UniqueConstraint("content_hash", name="uq_proposal_hash"),)

    id              = Column(Integer, primary_key=True, index=True)
    client_name     = Column(String(500), nullable=False)
    opportunity     = Column(String(500), nullable=False)
    solution_domain = Column(String(300), nullable=True)
    content         = Column(Text, nullable=False)
    status          = Column(SAEnum(ProposalStatus), default=ProposalStatus.draft)
    version         = Column(Integer, default=1)
    content_hash    = Column(String(64), unique=True, nullable=False)
    # Segment 4 additions — file paths after doc_generator runs
    pdf_path        = Column(Text, nullable=True)
    docx_path       = Column(Text, nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id               = Column(Integer, primary_key=True, index=True)
    agent_name       = Column(String(100), nullable=False)
    workflow         = Column(String(100), nullable=True)
    task_description = Column(Text, nullable=True)
    input_hash       = Column(String(64), nullable=True)
    output_text      = Column(Text, nullable=True)
    output_hash      = Column(String(64), nullable=True)
    model_used       = Column(String(100), nullable=True)
    created_at       = Column(DateTime, default=datetime.utcnow)
