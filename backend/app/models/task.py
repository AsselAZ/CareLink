from enum import Enum
from datetime import date, time, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    Time,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

# Kategorien für Hilfeanfragen
class TaskCategory(str, Enum):
    SHOPPING = "shopping"
    CRAFT = "craft"
    FURNITURE = "furniture"
    APPOINTMENT = "appointment"
    WALK = "walk"
    TIME = "time"


# Status einer Hilfeanfrage
class TaskStatus(str, Enum):
    OPEN = "open"
    ACCEPTED = "accepted"
    DONE = "done"
    CANCELLED = "cancelled"


# Eine Hilfeanfrage erstellen
class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)

    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    category: Mapped[str] = mapped_column(
    String(30),
    ForeignKey(
        "categories.id",
        name="fk_tasks_category"
    ),
    index=True,
    )
    #reference integrity constraint to ensure that the category is one of the predefined categories
    status: Mapped[str] = mapped_column(
        String(20),
        default=TaskStatus.OPEN.value,
    )

    task_date: Mapped[date] = mapped_column(Date)

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )
    # address of the senior who created the task
    street: Mapped[str] = mapped_column(String(150))

    house_number: Mapped[str] = mapped_column(String(20))

    postal_code: Mapped[str] = mapped_column(String(10))

    city: Mapped[str] = mapped_column(String(100))

    # Geografische Koordinaten des Einsatzortes
    latitude: Mapped[float] = mapped_column(Float)

    longitude: Mapped[float] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
    )

    senior_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
    )

    helper_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    senior = relationship(
        "User",
        foreign_keys=[senior_id],
    )

    helper = relationship(
        "User",
        foreign_keys=[helper_id],
    )
    
    senior_confirmed: Mapped[bool] = mapped_column(
    Boolean,
    default=False,
    )

    helper_confirmed: Mapped[bool] = mapped_column(
    Boolean,
    default=False,
    )   
    #prüf bedidngungen für die Zeit und die Koordinaten der Aufgabe
    __table_args__ = (
    CheckConstraint(
        "end_time > start_time",
        name="ck_task_time_period",
    ),
    CheckConstraint(
        "latitude BETWEEN -90 AND 90",
        name="ck_task_latitude",
    ),
    CheckConstraint(
        "longitude BETWEEN -180 AND 180",
        name="ck_task_longitude",
    ),
    CheckConstraint(
        "status IN ('open', 'accepted', 'done', 'cancelled')",
        name="ck_task_status",
    ),
)