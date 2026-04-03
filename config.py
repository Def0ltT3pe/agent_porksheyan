"""
Конфигурация агента
Загружает настройки из .env файла
"""

import os
import socket
from dotenv import load_dotenv

# Загружаем .env файл
load_dotenv()


class Config:
    """Класс с настройками агента"""
    
    # ============================================
    # НАСТРОЙКИ СЕРВЕРА
    # ============================================
    
    # URL центрального сервера
    API_URL = os.getenv('API_URL', 'http://localhost:8000')
    
    # ============================================
    # НАСТРОЙКИ АГЕНТА
    # ============================================
    
    # Имя агента (из .env или hostname)
    AGENT_NAME = os.getenv('AGENT_NAME', socket.gethostname())
    
    # Токен агента (заполняется после регистрации)
    AGENT_TOKEN = os.getenv('AGENT_TOKEN')
    
    # ============================================
    # ВРЕМЕННЫЕ ИНТЕРВАЛЫ (в секундах)
    # ============================================
    
    # Как часто отправлять heartbeat (сигнал "я жив")
    HEARTBEAT_INTERVAL = int(os.getenv('HEARTBEAT_INTERVAL', 30))
    
    # Как часто проверять наличие новых задач
    TASK_POLL_INTERVAL = int(os.getenv('TASK_POLL_INTERVAL', 5))
    
    # Таймаут выполнения задачи (секунды)
    TASK_TIMEOUT = int(os.getenv('TASK_TIMEOUT', 60))
    
    # ============================================
    # ОГРАНИЧЕНИЯ
    # ============================================
    
    # Максимум параллельных задач
    MAX_CONCURRENT_TASKS = int(os.getenv('MAX_CONCURRENT_TASKS', 2))
    
    # Максимум повторных попыток при ошибках
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', 3))
    
    # ============================================
    # ЛОГИРОВАНИЕ
    # ============================================
    
    # Уровень логирования (DEBUG, INFO, WARNING, ERROR)
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    # Файл для логов (если None - вывод в консоль)
    LOG_FILE = os.getenv('LOG_FILE')
    
    # ============================================
    # БЕЗОПАСНОСТЬ
    # ============================================
    
    # Разрешённые команды (белый список)
    ALLOWED_COMMANDS = [
        "df", "free", "uptime", "whoami", "hostname",
        "date", "ps aux", "netstat -tulpn", "ss -tulpn",
        "ip addr", "ifconfig", "ping -c 4", "traceroute"
    ]
    
    # Запрещённые команды (чёрный список)
    BLOCKED_COMMANDS = [
        "rm", "dd", "mkfs", "format", "shutdown", "reboot",
        "halt", "poweroff", "kill", "pkill", "killall",
        "chmod", "chown", "passwd", "sudo", "su"
    ]
    
    # ============================================
    # МЕТОДЫ ДЛЯ ПРОВЕРКИ
    # ============================================
    
    @classmethod
    def is_command_allowed(cls, command: str) -> bool:
        """Проверяет, разрешена ли команда"""
        cmd_lower = command.lower()
        
        # Проверка чёрного списка
        for blocked in cls.BLOCKED_COMMANDS:
            if blocked in cmd_lower:
                return False
        
        # Проверка белого списка
        for allowed in cls.ALLOWED_COMMANDS:
            if cmd_lower.startswith(allowed.split()[0]):
                return True
        
        return False
    
    @classmethod
    def validate(cls) -> bool:
        """Проверяет обязательные настройки"""
        if not cls.API_URL:
            print("❌ Ошибка: API_URL не указан")
            return False
        
        if not cls.AGENT_NAME:
            print("❌ Ошибка: AGENT_NAME не указан")
            return False
        
        return True
    
    @classmethod
    def display(cls) -> None:
        """Выводит все настройки (для отладки)"""
        print("\n" + "="*50)
        print("📋 ТЕКУЩИЕ НАСТРОЙКИ АГЕНТА")
        print("="*50)
        print(f"🔗 API_URL: {cls.API_URL}")
        print(f"📡 AGENT_NAME: {cls.AGENT_NAME}")
        print(f"🔑 AGENT_TOKEN: {cls.AGENT_TOKEN[:20] + '...' if cls.AGENT_TOKEN else 'Не задан'}")
        print(f"💓 HEARTBEAT_INTERVAL: {cls.HEARTBEAT_INTERVAL} сек")
        print(f"⏱️ TASK_POLL_INTERVAL: {cls.TASK_POLL_INTERVAL} сек")
        print(f"⚡ MAX_CONCURRENT_TASKS: {cls.MAX_CONCURRENT_TASKS}")
        print(f"📝 LOG_LEVEL: {cls.LOG_LEVEL}")
        print("="*50 + "\n")


# Создаём экземпляр для удобного импорта
config = Config()