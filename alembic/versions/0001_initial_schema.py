"""Initial schema with pgvector extension, hunt_runs, job_postings, and profile_chunks.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "hunt_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("queries", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("collected_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("deduplicated_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("filtered_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("approved_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notified_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_hunt_runs_status", "hunt_runs", ["status"])

    op.create_table(
        "job_postings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("hunt_runs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("url", sa.Text(), nullable=False, unique=True),
        sa.Column("url_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("company", sa.String(length=200), nullable=False),
        sa.Column("seniority", sa.String(length=32), nullable=False),
        sa.Column("work_model", sa.String(length=32), nullable=False),
        sa.Column("location", sa.String(length=200), nullable=True),
        sa.Column("required_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "eliminatory_requirements", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("raw_description", sa.Text(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("is_compatible", sa.Boolean(), nullable=False),
        sa.Column("matched_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_gaps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("resume_highlights", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("application_status", sa.String(length=32), nullable=False, server_default="new"),
        sa.Column("notified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_job_postings_run_id", "job_postings", ["run_id"])
    op.create_index("ix_job_postings_url_hash", "job_postings", ["url_hash"])
    op.create_index("ix_job_postings_seniority", "job_postings", ["seniority"])
    op.create_index("ix_job_postings_work_model", "job_postings", ["work_model"])
    op.create_index("ix_job_postings_score", "job_postings", ["score"])
    op.create_index("ix_job_postings_is_compatible", "job_postings", ["is_compatible"])
    op.create_index("ix_job_postings_application_status", "job_postings", ["application_status"])
    op.create_index("ix_job_postings_score_compatible", "job_postings", ["score", "is_compatible"])
    op.create_index(
        "ix_job_postings_filters", "job_postings", ["seniority", "work_model", "is_compatible"]
    )

    op.create_table(
        "profile_chunks",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("source_file", sa.String(length=255), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_profile_chunks_source_file", "profile_chunks", ["source_file"])
    op.execute(
        "CREATE INDEX ix_profile_chunks_content_fts "
        "ON profile_chunks USING GIN (to_tsvector('simple', content))"
    )
    op.execute(
        "CREATE INDEX ix_profile_chunks_embedding_hnsw "
        "ON profile_chunks USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.drop_table("profile_chunks")
    op.drop_table("job_postings")
    op.drop_table("hunt_runs")
