"""TaskFlow: a small task-list API used to demonstrate a DevOps workflow."""
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import Boolean, Integer, String, create_engine, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

# Where the data lives. Locally: a SQLite file. In Docker (Milestone 3): PostgreSQL.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./taskflow.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    done: Mapped[bool] = mapped_column(Boolean, default=False)


Base.metadata.create_all(engine)


class TaskIn(BaseModel):
    title: str


class TaskOut(BaseModel):
    id: int
    title: str
    done: bool


def to_out(task: Task) -> TaskOut:
    return TaskOut(id=task.id, title=task.title, done=task.done)


app = FastAPI(title="TaskFlow")


@app.get("/health")
def health():
    """Used by health checks and monitoring: also checks the database answers."""
    with Session(engine) as session:
        session.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/tasks", response_model=list[TaskOut])
def list_tasks():
    with Session(engine) as session:
        return [to_out(t) for t in session.scalars(select(Task).order_by(Task.id))]


@app.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(task: TaskIn):
    with Session(engine) as session:
        new = Task(title=task.title)
        session.add(new)
        session.commit()
        session.refresh(new)
        return to_out(new)


@app.patch("/tasks/{task_id}/done", response_model=TaskOut)
def complete_task(task_id: int):
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        task.done = True
        session.commit()
        session.refresh(task)
        return to_out(task)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        session.delete(task)
        session.commit()
