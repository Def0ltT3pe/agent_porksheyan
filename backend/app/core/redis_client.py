import redis
import json

redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

QUEUE_NAME = 'tasks'

def push_task(task_id: int, task_type: str, payload: dict) -> None:
    """FastAPI кладёт задачу в очередь"""
    task = {
        "id": task_id,
        "type": task_type,
        "payload": payload
    }
    redis_client.lpush(QUEUE_NAME, json.dumps(task))

def pop_task(agent_id: int, timeout: int = 5) -> dict | None:
    """Агент забирает задачу из очереди"""
    result = redis_client.brpop(QUEUE_NAME, timeout=timeout)
    if result:
        _, task_json = result
        return json.loads(task_json)
    return None

def set_agent_heartbeat(agent_id: str, ttl: int = 30) -> None:
    """Агент сообщает что живой"""
    redis_client.set(f'agent:{agent_id}:heartbeat', 1, ex=ttl)

def is_agent_alive(agent_id: str) -> bool:
    """Проверить живой ли агент"""
    return redis_client.exists(f'agent:{agent_id}:heartbeat') == 1
