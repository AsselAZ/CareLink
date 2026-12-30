"""Helferprofile und Voraussetzungen für die Vermittlung."""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.user import User


class HelperProfile(Base):
    __tablename__ = "helper_profiles"
    __table_args__ = (
        CheckConstraint("role = 'helper'", name="ck_helper_role"),
        ForeignKeyConstraint(
            ["user_id", "role"], ["users.id", "users.role"], ondelete="CASCADE"
        ),
    )

    user_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    role: Mapped[str] = mapped_column(String(20), server_default="helper")
    user: Mapped[User] = relationship(back_populates="helper_profile")

    @property
    def coordinates(self) -> tuple[float, float] | None:
        address = self.user.address
        if address is None or address.latitude is None or address.longitude is None:
            return None
        return address.latitude, address.longitude


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)


class HelperCategory(Base):
    __tablename__ = "helper_categories"

    helper_id: Mapped[int] = mapped_column(
        ForeignKey("helper_profiles.user_id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"), primary_key=True)


class Availability(Base):
    __tablename__ = "availabilities"
    __table_args__ = (CheckConstraint("ends_at > starts_at", name="ck_available_period"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    helper_id: Mapped[int] = mapped_column(
        ForeignKey("helper_profiles.user_id", ondelete="CASCADE"), index=True
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
