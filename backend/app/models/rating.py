from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Rating(Base):
    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    assignment_id: Mapped[int] = mapped_column(
        ForeignKey(
            "assignments.id",
            name="fk_ratings_assignment"
        ),
        nullable=False,
    )

    stars: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "stars BETWEEN 1 AND 5",
            name="ck_rating_stars",
        ),
        UniqueConstraint(
            "assignment_id",
            name="uq_rating_assignment",
        ),
    )