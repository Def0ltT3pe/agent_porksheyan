import os

class Config:
    API_URL = "http://127.0.0.1:8000"

    AGENT_NAME = "agent-1"
    AGENT_TOKEN = None  # сначала None!

    HEARTBEAT_INTERVAL = 5
    TASK_POLL_INTERVAL = 3

    MAX_CONCURRENT_TASKS = 2
    TASK_TIMEOUT = 30

    API_TIMEOUT = 5
    API_RETRIES = 3

    DEBUG_MODE = True
    LOG_HEARTBEAT = True
    LOG_TASK_DETAILS = True

    STANDALONE_MODE = False
    ONESHOT_MODE = False

    AGENT_VERSION = "1.0"

    AGENT_GROUP = "default"
    AGENT_TAGS = []
    AGENT_DESCRIPTION = "Test agent"

    def validate(self):
        return True

    def setup_logging(self):
        import logging
        logging.basicConfig(level=logging.INFO)



    def display(self):
        print("=== CONFIG ===")
        for key, value in self.__dict__.items():
            if not key.startswith("_"):
                print(f"{key}: {value}")

config = Config()