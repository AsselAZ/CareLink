from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models.assignment import Assignment, AssignmentStatus
from app.models.message import Message
from app.models.notification import Notification
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.messages import MessageCreate


router = APIRouter(
    prefix="/tasks",
    tags=["Messages"],
)


# Berechtigung für einen Nachrichtenverlauf überprüfen
def get_chat_assignment(
    task_id: int,
    assignment_id: int,
    current_user: User,
    db: Session,
    for_update: bool = False,
) -> tuple[Task, Assignment]:

    query = select(Task).where(Task.id == task_id)

    if for_update:
        query = query.with_for_update()

    task = db.scalar(query)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Hilfsanfrage nicht gefunden.",
        )

    assignment = db.scalar(
        select(Assignment).where(
            Assignment.id == assignment_id,
            Assignment.task_id == task.id,
            Assignment.status == AssignmentStatus.ACCEPTED.value,
        )
    )

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Keine passende Vermittlung gefunden.",
        )

    if current_user.id not in (
        task.senior_id,
        assignment.helper_id,
    ):
        raise HTTPException(
            status_code=403,
            detail="Kein Zugriff auf diesen Nachrichtenverlauf.",
        )

    if task.status not in (
        TaskStatus.ACCEPTED.value,
        TaskStatus.DONE.value,
    ):
        raise HTTPException(
            status_code=409,
            detail="Der Nachrichtenverlauf ist nicht verfügbar.",
        )

    return task, assignment


# Nachricht senden
@router.post(
    "/{task_id}/messages",
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    task_id: int,
    assignment_id: int,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task, assignment = get_chat_assignment(
        task_id,
        assignment_id,
        current_user,
        db,
        for_update=True,
    )

    if task.status != TaskStatus.ACCEPTED.value:
        raise HTTPException(
            status_code=409,
            detail="Die Hilfsleistung wurde bereits abgeschlossen.",
        )

    text = message_data.message.strip()

    if not text:
        raise HTTPException(
            status_code=422,
            detail="Die Nachricht darf nicht leer sein.",
        )

    new_message = Message(
        task_id=task.id,
        assignment_id=assignment.id,
        sender_id=current_user.id,
        message=text,
    )

    if current_user.id == task.senior_id:
        recipient_id = assignment.helper_id
    else:
        recipient_id = task.senior_id

    notification = Notification(
        user_id=recipient_id,
        message=(
            f"Sie haben eine neue Nachricht zur "
            f"Hilfsanfrage '{task.title}' erhalten."
        ),
    )

    db.add(new_message)
    db.add(notification)

    db.commit()
    db.refresh(new_message)

    return new_message


# Nachrichtenverlauf abrufen
@router.get("/{task_id}/messages")
def get_messages(
    task_id: int,
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task, assignment = get_chat_assignment(
        task_id,
        assignment_id,
        current_user,
        db,
    )

    messages = db.scalars(
        select(Message)
        .where(
            Message.task_id == task.id,
            Message.assignment_id == assignment.id,
        )
        .order_by(
            Message.created_at.asc(),
            Message.id.asc(),
        )
    ).all()

    return messages