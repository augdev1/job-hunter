"""Add discarded_jobs JSONB column to hunt_runs for real-time filter transparency.

Revision ID: 0003_add_hunt_discarded_jobs
Revises: 0002_add_tailored_resumes
Create Date: 2026-12-13
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_add_hunt_discarded_jobs"
down_revision: str | None = "0002_add_tailored_resumes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "hunt_runs",
        sa.Column(
            "discarded_jobs",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )


def downgrade() -> None:
    op.drop_column("hunt_runs", "discarded_jobs")
