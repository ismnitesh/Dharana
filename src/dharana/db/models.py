"""PostgreSQL storage for redacted episodes and their audit trail."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {str: Text, datetime: DateTime(timezone=True)}


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        UniqueConstraint("owner_id", "slug"),
        UniqueConstraint("owner_id", "id"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[str]
    slug: Mapped[str]
    description: Mapped[str] = mapped_column(server_default="")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Episode(Base):
    __tablename__ = "episodes"
    id: Mapped[str] = mapped_column(primary_key=True)
    owner_id: Mapped[str]
    project_id: Mapped[UUID]
    title: Mapped[str]
    raw_content_redacted: Mapped[str]
    content_sha256: Mapped[str]
    memory_type: Mapped[str]
    source_agent: Mapped[str] = mapped_column(server_default="unknown")
    tags: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    idempotency_key: Mapped[str | None]
    redactions_applied: Mapped[int] = mapped_column(server_default="0")
    status: Mapped[str] = mapped_column(server_default="queued")
    error_message: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    processed_at: Mapped[datetime | None]
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "project_id"],
            ["projects.owner_id", "projects.id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("owner_id", "project_id", "idempotency_key"),
        Index(
            "idx_episodes_dedup",
            "owner_id",
            "project_id",
            "content_sha256",
            unique=True,
        ),
        Index(
            "idx_episodes_owner_project_created",
            "owner_id",
            "project_id",
            created_at.desc(),
        ),
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    owner_id: Mapped[str]
    actor_client_id: Mapped[str]
    tool_name: Mapped[str]
    resource_id: Mapped[str | None]
    latency_ms: Mapped[int]
    status_code: Mapped[str]
    reason_redacted: Mapped[str | None]
    invalid_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    __table_args__ = (
        Index(
            "uq_manual_fact",
            "owner_id",
            "resource_id",
            unique=True,
            postgresql_where=text("tool_name = 'invalidate_fact'"),
        ),
        Index("idx_audit_events_owner_created", "owner_id", created_at.desc()),
    )
