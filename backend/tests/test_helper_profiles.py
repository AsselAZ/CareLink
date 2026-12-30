"""Run from backend with python -m unittest discover -s tests."""
import os
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

with patch.dict(os.environ, DATABASE_URL="sqlite://"):
    from app.api.users import register_user
    from app.db.database import Base
    from app.models import Address, Availability, Category, HelperCategory, HelperProfile, User
    from app.schemas.user import UserCreate


class HelperTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        Base.metadata.create_all(engine)
        self.db = Session(engine)
        self.addCleanup(engine.dispose)
        self.addCleanup(self.db.close)
        for role in ["helper", "senior"]:
            data = UserCreate(first_name="Test", last_name="Person", role=role,
                              email=role+"@example.org", password="test-only", birth_date="1980-01-01")
            register_user(data, self.db)
        self.profile = self.db.scalar(select(HelperProfile))

    def test_registration(self):
        self.assertEqual(self.db.scalars(select(HelperProfile)).all(), [self.profile])
        self.assertEqual(self.profile.user.role, "helper")

    def test_role(self):
        senior = self.db.scalar(select(User).where(User.role == "senior"))
        self.db.add(HelperProfile(user_id=senior.id))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_coordinates(self):
        self.assertIsNone(self.profile.coordinates)
        self.profile.user.address = Address(latitude=51.2, longitude=7.1)
        self.assertEqual(self.profile.coordinates, (51.2, 7.1))

    def test_duplicate(self):
        self.db.add(Category(id="shopping", name="Einkaufen"))
        self.db.flush()
        for _ in range(2):
            self.db.add(HelperCategory(helper_id=self.profile.user_id, category_id="shopping"))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_time(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        self.db.add(Availability(helper_id=self.profile.user_id, starts_at=now, ends_at=now))
        with self.assertRaises(IntegrityError):
            self.db.commit()
