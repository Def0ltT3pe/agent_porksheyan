import redis
import json

# Подключение к Redis
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

QUEUE_NAME = 'tasks'

def push_task(task: dict):
    """Положить задачу в очередь"""
    r.lpush(QUEUE_NAME, json.dumps(task))
    print(f"Задача добавлена: {task}")

def pop_task():
    """Забрать задачу из очереди (ждёт если очередь пуста)"""
    result = r.brpop(QUEUE_NAME, timeout=5)
    if result:
        _, task_json = result
        task = json.loads(task_json)
        print(f"Задача получена: {task}")
        return task
    return None

# Тест
if __name__ == '__main__':
    push_task({"id": 1, "type": "check_host", "target": "192.168.1.1"})
    task = pop_task()
    print(f"Результат: {task}")