from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import require_senior, get_current_user
from app.db.database import get_db
from app.models.rating import Rating
from app.models.task import Task, TaskStatus
from app.models.assignment import Assignment, AssignmentStatus
from app.models.user import User
from app.models.notification import Notification
from app.schemas.rating import RatingCreate


router = APIRouter(tags=["Ratings"])


# Bewertung abgeben
@router.post("/{task_id}/rating", status_code=status.HTTP_201_CREATED)
def create_rating(
    task_id: int,
    rating_data: RatingCreate,
    current_user: User = Depends(require_senior),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Hilfsanfrage nicht gefunden.",
        )

    if task.senior_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Sie dürfen diese Hilfsanfrage nicht bewerten.",
        )

    if task.status != TaskStatus.DONE.value:
        raise HTTPException(
            status_code=400,
            detail="Die Hilfsleistung ist noch nicht abgeschlossen.",
        )

    assignment = db.scalar(
        select(Assignment).where(
            Assignment.task_id == task.id,
            Assignment.status == AssignmentStatus.ACCEPTED.value,
        )
    )

    if assignment is None:
        raise HTTPException(
            status_code=400,
            detail="Keine angenommene Vermittlung gefunden.",
        )

    existing_rating = db.scalar(
        select(Rating).where(
            Rating.assignment_id == assignment.id
        )
    )

    if existing_rating is not None:
        raise HTTPException(
            status_code=409,
            detail="Diese Vermittlung wurde bereits bewertet.",
        )

    new_rating = Rating(
        assignment_id=assignment.id,
        stars=rating_data.stars,
        comment=rating_data.comment,
    )

    notification = Notification(
        user_id=assignment.helper_id,
        message=(
            f"Sie haben für die Hilfsanfrage "
            f"'{task.title}' eine neue Bewertung erhalten."
        ),
    )

    db.add(new_rating)
    db.add(notification)

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        if getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None,
        ) == "uq_rating_assignment":
            raise HTTPException(
                status_code=409,
                detail="Diese Vermittlung wurde bereits bewertet.",
            ) from exc

        raise

    db.refresh(new_rating)

    return new_rating


# Bewertungen eines Helfers abrufen
@router.get("/users/{user_id}/ratings")
def get_user_ratings(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ratings = db.execute(
        select(
            Rating.stars,
            Rating.comment,
            Rating.created_at,
        )
        .join(
            Assignment,
            Rating.assignment_id == Assignment.id,
        )
        .where(Assignment.helper_id == user_id)
        .order_by(Rating.created_at.desc())
    ).mappings().all()

    return ratings


# Bewertungsdurchschnitt eines Helfers
@router.get("/users/{user_id}/rating-summary")
def get_user_rating_summary(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    average, count = db.execute(
        select(
            func.avg(Rating.stars),
            func.count(Rating.id),
        )
        .join(
            Assignment,
            Rating.assignment_id == Assignment.id,
        )
        .where(Assignment.helper_id == user_id)
    ).one()

    return {
        "user_id": user_id,
        "average_rating": (
            round(float(average), 2)
            if average is not None
            else None
        ),
        "rating_count": count,
    }