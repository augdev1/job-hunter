"""Add tailored_resumes table for Resume Agent caching.

Revision ID: 0002_add_tailored_resumes
Revises: 0001_initial_schema
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_add_tailored_resumes"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tailored_resumes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "job_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("job_postings.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("headline", sa.String(length=300), nullable=False),
        sa.Column("professional_summary", sa.Text(), nullable=False),
        sa.Column("ats_keywords", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("highlighted_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("tailored_projects", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("cover_note", sa.Text(), nullable=False),
        sa.Column("markdown_resume", sa.Text(), nullable=False),
        sa.Column("ats_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("audit_warnings", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_used", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tailored_resumes_job_id", "tailored_resumes", ["job_id"], unique=True)


def downgrade() -> None:
    op.drop_table("tailored_resumes")
