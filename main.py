from fastapi import FastAPI, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import Dict, Any
import secrets
from datetime import datetime

from app.database import (
    get_db, Agent, Task, User,
    create_agent, get_agent, get_all_agents, update_agent_status, delete_agent,
    create_task, get_task, get_next_task, get_tasks_by_agent, get_all_tasks, get_tasks_by_user,
    update_task_status, complete_task, fail_task,
    get_user_by_email, create_user, update_user_token, get_user_by_token, clear_user_token
)
from app.auth import get_password_hash, verify_password
from app.redis_client import push_task, pop_task   # предполагается, что redis_client у вас есть

app = FastAPI(title="Agent System with Users")

# ========== DEPENDENCY: получить текущего пользователя по токену ==========
def get_current_user(
    x_user_token: str = Header(...),
    db: Session = Depends(get_db)
) -> User:
    user = get_user_by_token(db, x_user_token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or missing token")
    return user

# =========================
# 🔹 ПОЛЬЗОВАТЕЛИ (регистрация/логин)
# =========================
@app.post("/register")
def register(
    user_data: Dict[str, Any],
    db: Session = Depends(get_db)
):
    email = user_data.get("email")
    password = user_data.get("password")
    username = user_data.get("username")
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password required")
    if get_user_by_email(db, email):
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = get_password_hash(password)
    user = create_user(db, email=email, hashed_password=hashed, username=username, role="user")
    token = secrets.token_urlsafe(32)
    update_user_token(db, user.id, token)
    return {
        "user_id": user.id,
        "email": user.email,
        "username": user.username,
        "token": token
    }

@app.post("/login")
def login(
    credentials: Dict[str, Any],
    db: Session = Depends(get_db)
):
    email = credentials.get("email")
    password = credentials.get("password")
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password required")
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_urlsafe(32)
    update_user_token(db, user.id, token)
    return {
        "user_id": user.id,
        "email": user.email,
        "username": user.username,
        "token": token
    }

@app.post("/logout")
def logout(
    x_user_token: str = Header(...),
    db: Session = Depends(get_db)
):
    user = get_user_by_token(db, x_user_token)
    if user:
        clear_user_token(db, user.id)
    return {"ok": True}

# =========================
# 🔹 АГЕНТЫ (без изменений, но можно добавить защиту для админов)
# =========================
@app.post("/agents/register")
def register_agent(data: Dict[str, Any], db: Session = Depends(get_db)):
    token = secrets.token_urlsafe(32)
    agent = create_agent(
        db=db,
        name=data.get("name", "unknown"),
        token=token,
        description=data.get("description"),
        tags=data.get("tags")
    )
    return {"agent_id": agent.id, "token": token}

@app.post("/agents/heartbeat")
def heartbeat(data: Dict[str, Any], x_agent_token: str = Header(...), db: Session = Depends(get_db)):
    agent = get_agent(db, token=x_agent_token)
    if not agent:
        raise HTTPException(status_code=403, detail="Invalid token")
    update_agent_status(db, agent.id, "online")
    return {"ok": True}

@app.get("/agents")
def list_agents(db: Session = Depends(get_db)):
    return get_all_agents(db)

# =========================
# 🔹 ЗАДАЧИ (с привязкой к пользователю)
# =========================
@app.post("/tasks")
def create_task(
    task: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_task = create_task(
        db=db,
        agent_id=task["agent_id"],
        task_type=task["type"],
        user_id=current_user.id,
        payload=task.get("payload", {}),
        priority=task.get("priority", 0)
    )
    push_task(
        agent_id=db_task.agent_id,
        task_id=db_task.id,
        task_type=db_task.type,
        payload=db_task.payload
    )
    return db_task

@app.get("/agents/tasks/next")
def get_next_task_for_agent(
    x_agent_token: str = Header(...),
    db: Session = Depends(get_db)
):
    agent = get_agent(db, token=x_agent_token)
    if not agent:
        raise HTTPException(status_code=403, detail="Invalid token")
    task_data = pop_task(agent.id)
    if not task_data:
        return {}
    task = get_task(db, task_data["id"])
    if task:
        update_task_status(db, task.id, "running")
    return task_data

@app.patch("/tasks/{task_id}")
def update_task_status_agent(
    task_id: int,
    data: Dict[str, Any],
    x_agent_token: str = Header(...),
    db: Session = Depends(get_db)
):
    agent = get_agent(db, token=x_agent_token)
    if not agent:
        raise HTTPException(status_code=403)
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404)
    update_task_status(db, task_id, data.get("status", task.status))
    return {"ok": True}

@app.post("/tasks/{task_id}/result")
def submit_result(
    task_id: int,
    result: Dict[str, Any],
    x_agent_token: str = Header(...),
    db: Session = Depends(get_db)
):
    agent = get_agent(db, token=x_agent_token)
    if not agent:
        raise HTTPException(status_code=403)
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404)
    if result.get("status") == "completed":
        complete_task(db, task_id, result.get("result"), result.get("logs"))
    else:
        fail_task(db, task_id, result.get("result", "Unknown error"), result.get("logs"))
    return {"ok": True}

@app.get("/tasks")
def list_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_tasks_by_user(db, current_user.id)

@app.get("/tasks/{task_id}")
def get_task_by_id(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    task = get_task(db, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(status_code=404)
    return task