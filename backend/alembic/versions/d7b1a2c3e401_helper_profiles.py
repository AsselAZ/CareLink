"""Add helper profiles, categories and availability periods."""
from alembic import op
import sqlalchemy as sa

revision = "d7b1a2c3e401"
down_revision = "34c07ee13e4e"
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint("uq_users_id_role", "users", ["id", "role"])
    op.create_table(
        "helper_profiles",
        sa.Column("user_id", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="helper"),
        sa.CheckConstraint("role = 'helper'", name="ck_helper_role"),
        sa.ForeignKeyConstraint(
            ["user_id", "role"], ["users.id", "users.role"], ondelete="CASCADE"
        ),
    )
    op.execute("INSERT INTO helper_profiles (user_id) SELECT id FROM users WHERE role = 'helper'")
    categories = op.create_table(
        "categories",
        sa.Column("id", sa.String(30), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
    )
    op.bulk_insert(categories, [
        {"id": "appointment", "name": "Terminbegleitung"},
        {"id": "walk", "name": "Spazierengehen"},
        {"id": "shopping", "name": "Einkaufen"},
        {"id": "craft", "name": "Handwerk"},
        {"id": "furniture", "name": "Möbelhilfe"},
        {"id": "time", "name": "Zeit verbringen"},
    ])
    op.create_table(
        "helper_categories",
        sa.Column("helper_id", sa.Integer, sa.ForeignKey("helper_profiles.user_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("category_id", sa.String(30), sa.ForeignKey("categories.id"), primary_key=True),
    )
    op.create_table(
        "availabilities",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("helper_id", sa.Integer, sa.ForeignKey("helper_profiles.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("ends_at > starts_at", name="ck_available_period"),
    )
    op.create_index("ix_availabilities_helper_id", "availabilities", ["helper_id"])


def downgrade():
    op.drop_table("availabilities")
    op.drop_table("helper_categories")
    op.drop_table("categories")
    op.drop_table("helper_profiles")
    op.drop_constraint("uq_users_id_role", "users", type_="unique")
