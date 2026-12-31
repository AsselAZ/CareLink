from datetime import date, time
from enum import Enum

from pydantic import BaseModel, Field, model_validator


# Kategorien, die ein Senior auswählen kann
class TaskCategory(str, Enum):
    SHOPPING = "shopping"
    CRAFT = "craft"
    FURNITURE = "furniture"
    APPOINTMENT = "appointment"
    WALK = "walk"
    TIME = "time"


# Daten, die beim Erstellen einer Hilfeanfrage für bestimmte Kategorien erwartet werden     
class ShoppingDetailsCreate(BaseModel):
    shopping_list: str = Field(min_length=1)
    store: str | None = None


class AppointmentDetailsCreate(BaseModel):
    location: str = Field(min_length=2, max_length=200)
    appointment_type: str | None = None


class FurnitureDetailsCreate(BaseModel):
    weight_kg: float | None = Field(default=None, ge=0)
    floor: int | None = None
    elevator_available: bool | None = None


class CraftDetailsCreate(BaseModel):
    work_type: str = Field(min_length=2, max_length=150)
    required_tools: str | None = None
    difficulty: str | None = None

# Daten, die beim Erstellen einer Hilfeanfrage erwartet werden
class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str | None = None

    category: TaskCategory

    task_date: date
    start_time: time
    end_time: time

    street: str = Field(min_length=1)
    house_number: str = Field(min_length=1)
    postal_code: str = Field(min_length=1)
    city: str = Field(min_length=1)

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    shopping_details: ShoppingDetailsCreate | None = None
    appointment_details: AppointmentDetailsCreate | None = None
    furniture_details: FurnitureDetailsCreate | None = None
    craft_details: CraftDetailsCreate | None = None

    @model_validator(mode="after")
    def validate_times(self):
        if self.start_time.tzinfo or self.end_time.tzinfo:
            raise ValueError(
                "Bitte lokale Uhrzeiten ohne Zeitzone angeben."
            )

        if self.end_time <= self.start_time:
            raise ValueError(
                "Die Endzeit muss nach der Anfangszeit liegen."
            )

        return self

class ShoppingDetailsUpdate(BaseModel):
    shopping_list: str | None = None
    store: str | None = None


class AppointmentDetailsUpdate(BaseModel):
    location: str | None = None
    appointment_type: str | None = None


class FurnitureDetailsUpdate(BaseModel):
    weight_kg: float | None = Field(default=None, ge=0)
    floor: int | None = None
    elevator_available: bool | None = None


class CraftDetailsUpdate(BaseModel):
    work_type: str | None = None
    required_tools: str | None = None
    difficulty: str | None = None

class TaskUpdate(BaseModel):
    title: str | None = Field(
        default=None, min_length=3, max_length=150
    )
    description: str | None = None

    task_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None

    street: str | None = Field(default=None, min_length=1)
    house_number: str | None = Field(default=None, min_length=1)
    postal_code: str | None = Field(default=None, min_length=1)
    city: str | None = Field(default=None, min_length=1)

    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    shopping_details: ShoppingDetailsUpdate | None = None
    appointment_details: AppointmentDetailsUpdate | None = None
    furniture_details: FurnitureDetailsUpdate | None = None
    craft_details: CraftDetailsUpdate | None = None

    @model_validator(mode="after")
    def validate_update(self):

        for value in (self.start_time, self.end_time):
            if value is not None and value.tzinfo is not None:
                raise ValueError(
                    "Bitte lokale Uhrzeiten ohne Zeitzone angeben."
                )

        address_fields = {
            "street",
            "house_number",
            "postal_code",
            "city",
            "latitude",
            "longitude",
        }

        if self.model_fields_set & address_fields:
            if any(
                getattr(self, field) is None
                for field in address_fields
            ):
                raise ValueError(
                    "Die Einsatzadresse und Koordinaten "
                    "müssen vollständig angegeben werden."
                )

        return self