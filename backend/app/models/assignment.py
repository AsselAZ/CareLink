from datetime import datetime
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    text,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class AssignmentStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(primary_key=True)

    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id"),
        index=True,
    )

    helper_id: Mapped[int] = mapped_column(
        ForeignKey("helper_profiles.user_id"),
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=AssignmentStatus.PENDING.value,
        server_default="pending",
    )

# Timestamps for assignment requests and responses
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    # responded_at can be null because the helper can be assigned but not yet responded to the assignment
    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


# unique constraint to ensure that a task can only have one active assignment at a time
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected', 'cancelled')",
            name="ck_assignment_status",
        ),
        CheckConstraint(
            "responded_at IS NULL OR responded_at >= requested_at",
            name="ck_assignment_response_time",
        ),
        Index(
            "uq_active_assignment_per_task",
            "task_id",
            unique=True,
            postgresql_where=text(
                "status IN ('pending', 'accepted')"
            ),
            sqlite_where=text(
                "status IN ('pending', 'accepted')"
            ),
        ),
    )