from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any, Optional
import secrets
from datetime import datetime

from app.database import SessionLocal, engine
from app import models

# Создаём таблицы при старте
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Agent Diagnostic System")


# Dependency для получения сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Pydantic схемы для запросов/ответов ---
class AgentRegister(BaseModel):
    name: str


class HeartbeatRequest(BaseModel):
    agent_id: int
    token: str


class TaskCreate(BaseModel):
    agent_id: int
    type: str
    payload: Dict[str, Any]


class TaskResultSubmit(BaseModel):
    status: str  # "done" или "failed"
    result: Optional[str] = None
    logs: Optional[str] = None


# --- Эндпоинты ---

@app.post("/agents/register")
def register_agent(data: AgentRegister, db: Session = Depends(get_db)):
    """Агент регистрируется и получает токен"""
    token = secrets.token_urlsafe(32)
    agent = models.Agent(name=data.name, token=token, status="online")
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return {"id": agent.id, "token": token}


@app.post("/agents/heartbeat")
def heartbeat(data: HeartbeatRequest, db: Session = Depends(get_db)):
    """Агент сообщает, что жив"""
    agent = db.query(models.Agent).filter(
        models.Agent.id == data.agent_id,
        models.Agent.token == data.token
    ).first()
    if not agent:
        raise HTTPException(status_code=403, detail="Invalid agent or token")
    agent.last_seen = datetime.utcnow()
    agent.status = "online"
    db.commit()
    return {"ok": True}


@app.get("/agents")
def list_agents(db: Session = Depends(get_db)):
    """Список всех агентов (для UI)"""
    agents = db.query(models.Agent).all()
    return agents


@app.post("/tasks")
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Создать новую задачу для агента"""
    db_task = models.Task(
        agent_id=task.agent_id,
        type=task.type,
        payload=task.payload
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.get("/tasks/next/{agent_id}")
def get_next_task(agent_id: int, token: str, db: Session = Depends(get_db)):
    """Агент запрашивает следующую задачу. Возвращает задачу или null"""
    # Проверка токена
    agent = db.query(models.Agent).filter(
        models.Agent.id == agent_id,
        models.Agent.token == token
    ).first()
    if not agent:
        raise HTTPException(status_code=403, detail="Invalid token")

    # Находим первую pending задачу для этого агента
    task = db.query(models.Task).filter(
        models.Task.agent_id == agent_id,
        models.Task.status == "pending"
    ).order_by(models.Task.created_at).first()

    if not task:
        return {"task": None}

    # Резервируем задачу
    task.status = "running"
    task.started_at = datetime.utcnow()
    db.commit()

    return {
        "task_id": task.id,
        "type": task.type,
        "payload": task.payload
    }


@app.post("/tasks/{task_id}/result")
def submit_result(task_id: int, result: TaskResultSubmit, db: Session = Depends(get_db)):
    """Агент отправляет результат выполнения задачи"""
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = result.status
    task.result = result.result
    task.logs = result.logs
    task.finished_at = datetime.utcnow()
    db.commit()
    return {"ok": True}


@app.get("/tasks")
def list_tasks(db: Session = Depends(get_db)):
    """Список всех задач (для UI)"""
    tasks = db.query(models.Task).all()
    return tasks


@app.get("/tasks/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db)):
    """Получить одну задачу с результатом"""
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404)
    return task