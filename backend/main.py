from datetime import datetime
from pathlib import Path
import shutil

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import services
from .auth import (
    create_access_token,
    get_current_user,
    require_admin,
)
from .db import Base, engine, ensure_task_completion_tracking, get_db


Base.metadata.create_all(bind=engine)
ensure_task_completion_tracking()

app = FastAPI(title="Project Management API")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# =========================
# SCHEMAS
# =========================
class UserCreate(BaseModel):
    full_name: str
    email: str
    password: str
    role: str = "user"


class LoginRequest(BaseModel):
    email: str
    password: str


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    status: str = "Not Started"
    priority: str = "Medium"
    due_date: str = ""
    completed_at: datetime | None = None
    assigned_to_id: int | None = None
    created_by_id: int | None = None


class TaskStatusUpdate(BaseModel):
    status: str
    user_id: int | None = None


class CommentCreate(BaseModel):
    task_id: int
    user_id: int
    comment: str


class PersonalDevelopmentPlanPayload(BaseModel):
    year: int
    theme: str
    subtitle: str = ""
    scripture_reference: str = ""
    scripture_text: str = ""
    purpose: str = ""
    vision: str = ""
    action_steps: list[str] = Field(default_factory=list)
    desired_outcome: str = ""
    months: list[dict] = Field(default_factory=list)
    book_log: list[dict] = Field(default_factory=list)
    quarterly_reflections: list[dict] = Field(default_factory=list)
    goals: list[dict] = Field(default_factory=list)


class BookQuotePayload(BaseModel):
    quote: str
    book_title: str
    author: str = ""
    page_number: str = ""
    tags: list[str] = Field(default_factory=list)
    reflection: str = ""
    is_favorite: bool = False


# =========================
# HEALTH
# =========================
@app.get("/")
def root():
    return {"message": "Project Management API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


# =========================
# USERS / AUTH
# =========================
@app.post("/users")
def create_user(
    payload: UserCreate,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = services.create_user(
        db=db,
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
        role=payload.role,
    )

    if not user:
        raise HTTPException(status_code=400, detail="User already exists")

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
    }


@app.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = services.authenticate_user(
        db=db,
        email=payload.email,
        password=payload.password,
    )

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    access_token = create_access_token(
        data={
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
        }
    )

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
        },
    }


@app.get("/users")
def list_users(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = services.get_users(db)

    return [
        {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
        }
        for user in users
    ]


# =========================
# TASKS
# =========================
@app.post("/tasks")
def create_task(
    payload: TaskCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = services.create_task(
        db=db,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        assigned_to_id=payload.assigned_to_id,
        created_by_id=current_user["user_id"],
    )

    return task_response(task, db)


@app.get("/tasks")
def list_tasks(
    current_user: dict = Depends(get_current_user),
    status: str | None = None,
    priority: str | None = None,
    assigned_to_id: int | None = None,
    search: str | None = None,
    include_archived_completed: bool = True,
    db: Session = Depends(get_db),
):
    tasks = services.get_tasks(
        db=db,
        status=status,
        priority=priority,
        assigned_to_id=assigned_to_id,
        search=search,
        include_archived_completed=include_archived_completed,
    )

    return [task_response(task, db) for task in tasks]


@app.put("/tasks/{task_id}/status")
def update_task_status(
    task_id: int,
    payload: TaskStatusUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = services.update_task_status(
        db=db,
        task_id=task_id,
        status=payload.status,
        user_id=current_user["user_id"],
    )

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return task_response(task, db)


@app.put("/tasks/{task_id}")
def update_task(
    task_id: int,
    payload: TaskCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = services.update_task(
        db=db,
        task_id=task_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        assigned_to_id=payload.assigned_to_id,
        completed_at=payload.completed_at,
        user_id=current_user["user_id"],
    )

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return task_response(task, db)


@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = services.delete_task(
        db=db,
        task_id=task_id,
        user_id=current_user["user_id"],
    )

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return {"message": "Task deleted successfully"}


# =========================
# COMMENTS
# =========================
@app.post("/comments")
def add_comment(
    payload: CommentCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = services.add_comment(
        db=db,
        task_id=payload.task_id,
        user_id=current_user["user_id"],
        comment=payload.comment,
    )

    user = services.get_user_by_id(db, comment.user_id)

    return {
        "id": comment.id,
        "task_id": comment.task_id,
        "user_id": comment.user_id,
        "user_name": user.full_name if user else "Unknown User",
        "comment": comment.comment,
        "created_at": str(comment.created_at),
    }


@app.get("/tasks/{task_id}/comments")
def get_task_comments(
    task_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comments = services.get_task_comments(
        db=db,
        task_id=task_id,
    )

    return [
        {
            "id": comment["id"],
            "task_id": comment["task_id"],
            "user_id": comment["user_id"],
            "user_name": comment["user_name"],
            "comment": comment["comment"],
            "created_at": str(comment["created_at"]),
        }
        for comment in comments
    ]


@app.delete("/comments/{comment_id}")
def delete_comment(
    comment_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = services.delete_comment(
        db=db,
        comment_id=comment_id,
        user_id=current_user["user_id"],
    )

    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    return {"message": "Comment deleted successfully"}


# =========================
# FILE UPLOADS
# =========================
@app.post("/tasks/{task_id}/files")
def upload_task_file(
    task_id: int,
    uploaded_by_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = services.get_task_by_id(db, task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    safe_filename = file.filename.replace("/", "_").replace("\\", "_")
    stored_filename = f"task_{task_id}_{safe_filename}"
    filepath = UPLOAD_DIR / stored_filename

    with filepath.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    task_file = services.add_task_file(
        db=db,
        task_id=task_id,
        filename=file.filename,
        filepath=str(filepath),
        uploaded_by_id=current_user["user_id"],
    )

    return {
        "id": task_file.id,
        "task_id": task_file.task_id,
        "filename": task_file.filename,
        "filepath": task_file.filepath,
        "uploaded_by_id": task_file.uploaded_by_id,
        "uploaded_at": str(task_file.uploaded_at),
    }


@app.get("/tasks/{task_id}/files")
def get_task_files(
    task_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    files = services.get_task_files(db=db, task_id=task_id)

    return [
        {
            "id": file.id,
            "task_id": file.task_id,
            "filename": file.filename,
            "filepath": file.filepath,
            "uploaded_by_id": file.uploaded_by_id,
            "uploaded_at": str(file.uploaded_at),
        }
        for file in files
    ]


@app.delete("/files/{file_id}")
def delete_task_file(
    file_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task_file = services.delete_task_file(
        db=db,
        file_id=file_id,
        user_id=current_user["user_id"],
    )

    if not task_file:
        raise HTTPException(status_code=404, detail="File not found")

    return {"message": "File deleted successfully"}


# =========================
# DASHBOARD / AUDIT
# =========================
@app.get("/dashboard/stats")
def get_dashboard_stats(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return services.get_dashboard_stats(db)


@app.get("/audit-logs")
def get_audit_logs(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = services.get_audit_logs(db)

    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "details": log.details,
            "created_at": str(log.created_at),
        }
        for log in logs
    ]


# =========================
# PERSONAL DEVELOPMENT
# =========================
@app.get("/personal-development/plans")
def list_personal_development_plans(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plans = services.get_personal_development_plans(
        db=db,
        owner_id=current_user["user_id"],
    )
    return [personal_development_plan_response(plan) for plan in plans]


@app.post("/personal-development/plans")
def create_personal_development_plan(
    payload: PersonalDevelopmentPlanPayload,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = services.create_personal_development_plan(
        db=db,
        owner_id=current_user["user_id"],
        plan_data=payload.dict(),
    )
    if not plan:
        raise HTTPException(
            status_code=409,
            detail="A personal development plan already exists for that year.",
        )
    return personal_development_plan_response(plan)


@app.put("/personal-development/plans/{plan_id}")
def update_personal_development_plan(
    plan_id: int,
    payload: PersonalDevelopmentPlanPayload,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = services.update_personal_development_plan(
        db=db,
        plan_id=plan_id,
        owner_id=current_user["user_id"],
        plan_data=payload.dict(),
    )
    if not plan:
        raise HTTPException(
            status_code=404,
            detail="Plan not found, or another plan already uses that year.",
        )
    return personal_development_plan_response(plan)


# =========================
# BOOK QUOTES
# =========================
@app.get("/book-quotes")
def list_book_quotes(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quotes = services.get_book_quotes(db=db, owner_id=current_user["user_id"])
    return [book_quote_response(quote) for quote in quotes]


@app.post("/book-quotes")
def create_book_quote(
    payload: BookQuotePayload,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.quote.strip():
        raise HTTPException(status_code=422, detail="Quote text is required.")
    if not payload.book_title.strip():
        raise HTTPException(status_code=422, detail="Book title is required.")

    quote_data = payload.dict()
    quote_data["quote"] = payload.quote.strip()
    quote_data["book_title"] = payload.book_title.strip()
    quote_data["author"] = payload.author.strip()
    quote_data["page_number"] = payload.page_number.strip()
    quote_data["tags"] = [tag.strip() for tag in payload.tags if tag.strip()]
    quote_data["reflection"] = payload.reflection.strip()

    quote = services.create_book_quote(
        db=db,
        owner_id=current_user["user_id"],
        quote_data=quote_data,
    )
    return book_quote_response(quote)


@app.put("/book-quotes/{quote_id}")
def update_book_quote(
    quote_id: int,
    payload: BookQuotePayload,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.quote.strip() or not payload.book_title.strip():
        raise HTTPException(
            status_code=422,
            detail="Quote text and book title are required.",
        )

    quote_data = payload.dict()
    quote_data["quote"] = payload.quote.strip()
    quote_data["book_title"] = payload.book_title.strip()
    quote_data["author"] = payload.author.strip()
    quote_data["page_number"] = payload.page_number.strip()
    quote_data["tags"] = [tag.strip() for tag in payload.tags if tag.strip()]
    quote_data["reflection"] = payload.reflection.strip()

    quote = services.update_book_quote(
        db=db,
        quote_id=quote_id,
        owner_id=current_user["user_id"],
        quote_data=quote_data,
    )
    if not quote:
        raise HTTPException(status_code=404, detail="Book quote not found.")
    return book_quote_response(quote)


@app.delete("/book-quotes/{quote_id}")
def delete_book_quote(
    quote_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deleted = services.delete_book_quote(
        db=db,
        quote_id=quote_id,
        owner_id=current_user["user_id"],
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Book quote not found.")
    return {"message": "Book quote deleted."}


# =========================
# RESPONSE HELPERS
# =========================
def personal_development_plan_response(plan):
    return {
        "id": plan.id,
        "owner_id": plan.owner_id,
        "year": plan.year,
        "theme": plan.theme,
        "subtitle": plan.subtitle or "",
        "scripture_reference": plan.scripture_reference or "",
        "scripture_text": plan.scripture_text or "",
        "purpose": plan.purpose or "",
        "vision": plan.vision or "",
        "action_steps": plan.action_steps or [],
        "desired_outcome": plan.desired_outcome or "",
        "months": plan.months or [],
        "book_log": plan.book_log or [],
        "quarterly_reflections": plan.quarterly_reflections or [],
        "goals": plan.goals or [],
        "created_at": str(plan.created_at) if plan.created_at else None,
        "updated_at": str(plan.updated_at) if plan.updated_at else None,
    }


def book_quote_response(quote):
    return {
        "id": quote.id,
        "owner_id": quote.owner_id,
        "quote": quote.quote,
        "book_title": quote.book_title,
        "author": quote.author or "",
        "page_number": quote.page_number or "",
        "tags": quote.tags or [],
        "reflection": quote.reflection or "",
        "is_favorite": bool(quote.is_favorite),
        "created_at": str(quote.created_at) if quote.created_at else None,
        "updated_at": str(quote.updated_at) if quote.updated_at else None,
    }


def task_response(task, db: Session):
    assigned_to_name = None
    created_by_name = None

    if task.assigned_to_id:
        assigned_user = services.get_user_by_id(db, task.assigned_to_id)
        assigned_to_name = assigned_user.full_name if assigned_user else None

    if task.created_by_id:
        created_user = services.get_user_by_id(db, task.created_by_id)
        created_by_name = created_user.full_name if created_user else None

    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "due_date": task.due_date,
        "assigned_to_id": task.assigned_to_id,
        "assigned_to_name": assigned_to_name,
        "created_by_id": task.created_by_id,
        "created_by_name": created_by_name,
        "created_at": str(task.created_at),
        "updated_at": str(task.updated_at) if task.updated_at else None,
        "completed_at": str(task.completed_at) if task.completed_at else None,
    }
