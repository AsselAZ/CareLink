from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import require_senior, require_helper
from app.db.database import get_db
from app.models.assignment import Assignment, AssignmentStatus
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.models.helper import HelperProfile
from app.models.notification import Notification


router = APIRouter(
    prefix="/tasks",
    tags=["Assignments"],
)


# Hilfsanfrage laden und für Änderungen sperren
def get_locked_task(
    task_id: int,
    db: Session,
) -> Task:

    task = db.scalar(
        select(Task)
        .where(Task.id == task_id)
        .with_for_update()
    )

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Hilfsanfrage nicht gefunden.",
        )

    return task


# Helfer gezielt anfragen
@router.post(
    "/{task_id}/request/{helper_id}",
    status_code=status.HTTP_201_CREATED,
)
def request_helper(
    task_id: int,
    helper_id: int,
    current_user: User = Depends(require_senior),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    # Nur der Ersteller darf einen Helfer auswählen
    if task.senior_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Diese Hilfsanfrage gehört nicht zu Ihnen.",
        )

    # Nur offene Hilfsanfragen dürfen vermittelt werden
    if task.status != TaskStatus.OPEN.value:
        raise HTTPException(
            status_code=409,
            detail="Die Hilfsanfrage ist nicht mehr offen.",
        )

    # Existenz des Helferprofils überprüfen
    helper = db.get(HelperProfile, helper_id)

    if helper is None:
        raise HTTPException(
            status_code=404,
            detail="Helferprofil nicht gefunden.",
        )

    # Bereits bestehende aktive Vermittlung überprüfen
    active_assignment = db.scalar(
        select(Assignment).where(
            Assignment.task_id == task.id,
            Assignment.status.in_([
                AssignmentStatus.PENDING.value,
                AssignmentStatus.ACCEPTED.value,
            ]),
        )
    )

    if active_assignment is not None:
        raise HTTPException(
            status_code=409,
            detail="Es besteht bereits eine aktive Vermittlung.",
        )

    # Frühere Ablehnung desselben Helfers überprüfen
    rejected_assignment = db.scalar(
        select(Assignment).where(
            Assignment.task_id == task.id,
            Assignment.helper_id == helper_id,
            Assignment.status == AssignmentStatus.REJECTED.value,
        )
    )

    if rejected_assignment is not None:
        raise HTTPException(
            status_code=409,
            detail="Dieser Helfer hat die Anfrage bereits abgelehnt.",
        )

    # Neue Vermittlung erstellen
    assignment = Assignment(
        task_id=task.id,
        helper_id=helper_id,
        status=AssignmentStatus.PENDING.value,
    )

    notification = Notification(
        user_id=helper_id,
        message=(
            f"Sie haben eine neue Hilfsanfrage "
            f"für '{task.title}' erhalten."
        ),
    )

    db.add(assignment)
    db.add(notification)

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        constraint_name = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "uq_active_assignment_per_task":
            raise HTTPException(
                status_code=409,
                detail="Es besteht bereits eine aktive Vermittlung.",
            ) from exc

        raise

    db.refresh(assignment)

    return {
        "message": "Vermittlungsanfrage wurde erstellt.",
        "assignment_id": assignment.id,
        "task_id": assignment.task_id,
        "helper_id": assignment.helper_id,
        "status": assignment.status,
        "requested_at": assignment.requested_at,
    }


# Eingegangene Vermittlungsanfragen abrufen
@router.get("/requests/mine")
def get_my_requests(
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    requests = db.execute(
        select(
            Assignment.id.label("assignment_id"),
            Assignment.task_id,
            Assignment.requested_at,
            Assignment.status.label("assignment_status"),
            Task.title,
            Task.description,
            Task.category,
            Task.task_date,
            Task.start_time,
            Task.end_time,
            Task.city,
        )
        .join(Task, Assignment.task_id == Task.id)
        .where(
            Assignment.helper_id == current_user.id,
            Assignment.status == AssignmentStatus.PENDING.value,
            Task.status == TaskStatus.OPEN.value,
        )
        .order_by(Assignment.requested_at.desc())
    ).mappings().all()

    return requests


# Ausstehende Vermittlung des angemeldeten Helfers laden
def get_pending_assignment(
    task_id: int,
    helper_id: int,
    db: Session,
) -> Assignment:

    assignment = db.scalar(
        select(Assignment)
        .where(
            Assignment.task_id == task_id,
            Assignment.helper_id == helper_id,
            Assignment.status == AssignmentStatus.PENDING.value,
        )
        .with_for_update()
    )

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Keine ausstehende Vermittlungsanfrage gefunden.",
        )

    return assignment


# Vermittlungsanfrage annehmen
@router.post("/{task_id}/accept")
def accept_task(
    task_id: int,
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    assignment = get_pending_assignment(
        task.id,
        current_user.id,
        db,
    )

    if task.status != TaskStatus.OPEN.value:
        raise HTTPException(
            status_code=409,
            detail="Die Hilfsanfrage ist nicht mehr offen.",
        )

    assignment.status = AssignmentStatus.ACCEPTED.value
    assignment.responded_at = func.now()

    task.status = TaskStatus.ACCEPTED.value

    notification = Notification(
        user_id=task.senior_id,
        message=(
            f"Ihre Hilfsanfrage '{task.title}' "
            f"wurde angenommen."
        ),
    )

    db.add(notification)

    db.commit()

    db.refresh(assignment)
    db.refresh(task)

    return {
        "message": "Hilfsanfrage wurde angenommen.",
        "task_id": task.id,
        "task_status": task.status,
        "assignment_id": assignment.id,
        "assignment_status": assignment.status,
        "helper_id": assignment.helper_id,
        "responded_at": assignment.responded_at,
    }


# Vermittlungsanfrage ablehnen
@router.post("/{task_id}/reject")
def reject_task(
    task_id: int,
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    assignment = get_pending_assignment(
        task.id,
        current_user.id,
        db,
    )

    if task.status != TaskStatus.OPEN.value:
        raise HTTPException(
            status_code=409,
            detail="Die Hilfsanfrage ist nicht mehr offen.",
        )

    assignment.status = AssignmentStatus.REJECTED.value
    assignment.responded_at = func.now()

    notification = Notification(
        user_id=task.senior_id,
        message=(
            f"Ihre Hilfsanfrage '{task.title}' wurde abgelehnt. "
            f"Sie können einen anderen Helfer auswählen."
        ),
    )

    db.add(notification)

    db.commit()

    db.refresh(assignment)

    return {
        "message": "Hilfsanfrage wurde abgelehnt.",
        "task_id": task.id,
        "task_status": task.status,
        "assignment_id": assignment.id,
        "assignment_status": assignment.status,
        "responded_at": assignment.responded_at,
    }


# Angenommene Hilfsanfragen des Helfers abrufen
@router.get("/accepted/mine")
def get_my_accepted_tasks(
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    tasks = db.execute(
        select(
            Task.id,
            Task.title,
            Task.description,
            Task.category,
            Task.status,
            Task.task_date,
            Task.start_time,
            Task.end_time,
            Task.street,
            Task.house_number,
            Task.postal_code,
            Task.city,
            Task.latitude,
            Task.longitude,
            Task.senior_id,
            Assignment.id.label("assignment_id"),
            Assignment.helper_id,
            Assignment.responded_at,
        )
        .join(Assignment, Assignment.task_id == Task.id)
        .where(
            Assignment.helper_id == current_user.id,
            Assignment.status == AssignmentStatus.ACCEPTED.value,
            Task.status == TaskStatus.ACCEPTED.value,
        )
        .order_by(Task.task_date, Task.start_time)
    ).mappings().all()

    return tasks

def get_accepted_assignment(
    task_id: int,
    db: Session,
) -> Assignment:

    assignment = db.scalar(
        select(Assignment)
        .where(
            Assignment.task_id == task_id,
            Assignment.status == AssignmentStatus.ACCEPTED.value,
        )
        .with_for_update()
    )

    if assignment is None:
        raise HTTPException(
            status_code=409,
            detail="Keine angenommene Vermittlung vorhanden.",
        )

    return assignment

def confirm_completion(
    task: Task,
    assignment: Assignment,
    current_user: User,
    db: Session,
):
    if task.status != TaskStatus.ACCEPTED.value:
        raise HTTPException(
            status_code=409,
            detail="Die Hilfsanfrage ist nicht in Bearbeitung.",
        )

    if current_user.id == task.senior_id:

        if task.senior_confirmed:
            raise HTTPException(
                status_code=409,
                detail="Sie haben den Abschluss bereits bestätigt.",
            )

        task.senior_confirmed = True
        recipient_id = assignment.helper_id

    elif current_user.id == assignment.helper_id:

        if task.helper_confirmed:
            raise HTTPException(
                status_code=409,
                detail="Sie haben den Abschluss bereits bestätigt.",
            )

        task.helper_confirmed = True
        recipient_id = task.senior_id

    else:
        raise HTTPException(
            status_code=403,
            detail="Sie sind an dieser Hilfsanfrage nicht beteiligt.",
        )

    # Beide Beteiligten haben die Durchführung bestätigt
    if task.senior_confirmed and task.helper_confirmed:

        task.status = TaskStatus.DONE.value

        message = (
            f"Die Hilfsleistung '{task.title}' "
            f"wurde erfolgreich abgeschlossen."
        )

    else:
        message = (
            f"Die Durchführung der Hilfsleistung "
            f"'{task.title}' wurde von der anderen "
            f"Person bestätigt."
        )

    notification = Notification(
        user_id=recipient_id,
        message=message,
    )

    db.add(notification)
    db.commit()
    db.refresh(task)

    return {
        "task_id": task.id,
        "task_status": task.status,
        "senior_confirmed": task.senior_confirmed,
        "helper_confirmed": task.helper_confirmed,
    }

@router.post("/{task_id}/confirm/senior")
def confirm_task_as_senior(
    task_id: int,
    current_user: User = Depends(require_senior),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    if task.senior_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Diese Hilfsanfrage gehört nicht zu Ihnen.",
        )

    assignment = get_accepted_assignment(
        task.id,
        db,
    )

    return confirm_completion(
        task,
        assignment,
        current_user,
        db,
    )

@router.get("/helper/done/mine")
def get_my_done_tasks_as_helper(
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    tasks = db.execute(
        select(
            Task.id,
            Task.title,
            Task.description,
            Task.category,
            Task.task_date,
            Task.status,
            Task.city,
            Task.senior_id,
            Assignment.id.label("assignment_id"),
            Assignment.helper_id,
        )
        .join(
            Assignment,
            Assignment.task_id == Task.id,
        )
        .where(
            Assignment.helper_id == current_user.id,
            Assignment.status == AssignmentStatus.ACCEPTED.value,
            Task.status == TaskStatus.DONE.value,
        )
        .order_by(Task.task_date.desc())
    ).mappings().all()

    return tasks

@router.get("/senior/done/mine")
def get_my_done_tasks_as_senior(
    current_user: User = Depends(require_senior),
    db: Session = Depends(get_db),
):
    tasks = db.execute(
        select(
            Task.id,
            Task.title,
            Task.description,
            Task.category,
            Task.task_date,
            Task.status,
            Task.city,
            Task.senior_id,
            Assignment.id.label("assignment_id"),
            Assignment.helper_id,
        )
        .join(
            Assignment,
            Assignment.task_id == Task.id,
        )
        .where(
            Task.senior_id == current_user.id,
            Task.status == TaskStatus.DONE.value,
            Assignment.status == AssignmentStatus.ACCEPTED.value,
        )
        .order_by(Task.task_date.desc())
    ).mappings().all()

    return tasks

@router.post("/{task_id}/cancel")
def cancel_task(
    task_id: int,
    current_user: User = Depends(require_senior),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    if task.senior_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Diese Hilfsanfrage gehört nicht zu Ihnen.",
        )

    if task.status not in (
        TaskStatus.OPEN.value,
        TaskStatus.ACCEPTED.value,
    ):
        raise HTTPException(
            status_code=409,
            detail="Diese Hilfsanfrage kann nicht storniert werden.",
        )

    assignment = db.scalar(
        select(Assignment)
        .where(
            Assignment.task_id == task.id,
            Assignment.status.in_([
                AssignmentStatus.PENDING.value,
                AssignmentStatus.ACCEPTED.value,
            ]),
        )
        .with_for_update()
    )

    if assignment is not None:

        assignment.status = AssignmentStatus.CANCELLED.value

        notification = Notification(
            user_id=assignment.helper_id,
            message=(
                f"Die Hilfsanfrage '{task.title}' "
                f"wurde storniert."
            ),
        )

        db.add(notification)

    task.status = TaskStatus.CANCELLED.value

    db.commit()
    db.refresh(task)

    return {
        "message": "Hilfsanfrage wurde storniert.",
        "task_id": task.id,
        "task_status": task.status,
    }

@router.post("/{task_id}/withdraw")
def withdraw_from_task(
    task_id: int,
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    if task.status != TaskStatus.ACCEPTED.value:
        raise HTTPException(
            status_code=409,
            detail="Ein Rückzug ist nicht mehr möglich.",
        )

    assignment = get_accepted_assignment(
        task.id,
        db,
    )

    if assignment.helper_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Sie sind dieser Hilfsanfrage nicht zugeordnet.",
        )

    assignment.status = AssignmentStatus.CANCELLED.value

    task.status = TaskStatus.OPEN.value

    task.helper_confirmed = False
    task.senior_confirmed = False

    notification = Notification(
        user_id=task.senior_id,
        message=(
            f"Der Helfer hat seine Zusage für "
            f"'{task.title}' zurückgezogen. "
            f"Sie können einen anderen Helfer auswählen."
        ),
    )

    db.add(notification)

    db.commit()

    db.refresh(task)
    db.refresh(assignment)

    return {
        "message": "Zusage wurde zurückgezogen.",
        "task_id": task.id,
        "task_status": task.status,
        "assignment_id": assignment.id,
        "assignment_status": assignment.status,
    }

@router.post("/{task_id}/confirm/helper")
def confirm_task_as_helper(
    task_id: int,
    current_user: User = Depends(require_helper),
    db: Session = Depends(get_db),
):
    task = get_locked_task(task_id, db)

    assignment = get_accepted_assignment(
        task.id,
        db,
    )

    if assignment.helper_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Sie sind dieser Hilfsanfrage nicht zugeordnet.",
        )

    return confirm_completion(
        task,
        assignment,
        current_user,
        db,
    )