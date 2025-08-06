from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app import models, schemas, database, auth

router = APIRouter(prefix="/tasks", tags=["Tasks"])
get_db = database.get_db

# ------------------- Create Task -------------------
@router.post("/", response_model=schemas.TaskOut)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # Check if user owns the project
    project = db.query(models.Project).filter(models.Project.id == task.project_id, models.Project.owner_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=403, detail="You don't own this project.")

    db_task = models.Task(**task.dict())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

# ------------------- List Tasks with Filtering -------------------
@router.get("/", response_model=List[schemas.TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    status: Optional[schemas.TaskStatus] = Query(None),
    priority: Optional[schemas.TaskPriority] = Query(None),
    due_date: Optional[str] = Query(None),
    project_id: Optional[int] = Query(None),
    sort_by: Optional[str] = Query(None, regex="^(priority|due_date)$"),
    limit: int = 10,
    offset: int = 0
):
    query = db.query(models.Task).join(models.Project).filter(models.Project.owner_id == current_user.id)

    if status:
        query = query.filter(models.Task.status == status)
    if priority:
        query = query.filter(models.Task.priority == priority)
    if due_date:
        query = query.filter(models.Task.due_date == due_date)
    if project_id:
        query = query.filter(models.Task.project_id == project_id)
    if sort_by:
        query = query.order_by(getattr(models.Task, sort_by))

    return query.offset(offset).limit(limit).all()

@router.get("/{id}", response_model=schemas.TaskOut)
def get_task(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    task = db.query(models.Task).join(models.Project).filter(models.Task.id == id, models.Project.owner_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.patch("/{id}", response_model=schemas.TaskOut)
def update_task(id: int, task_update: schemas.TaskCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    task = db.query(models.Task).join(models.Project).filter(models.Task.id == id, models.Project.owner_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    for key, value in task_update.dict().items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)

    return task

@router.delete("/{id}")
def delete_task(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    task = db.query(models.Task).join(models.Project).filter(models.Task.id == id, models.Project.owner_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"detail": "Task deleted"}
from app.celery_worker import send_task_notification_email

send_task_notification_email.delay(
    to_email="assigned_user@gmail.com",
    subject="New Task Assigned",
    message="You have a new task assigned. Check the system."
)
