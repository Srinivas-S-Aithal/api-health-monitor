"""All settings in one place. Each can be changed with an environment variable,
so we never edit code to change behaviour (useful in Docker)."""
import os

DB_PATH = os.getenv("DB_PATH", "data/monitor.db")
LOG_DIR = os.getenv("LOG_DIR", "logs")

CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "30"))          # seconds between automatic checks
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "5"))          # give up on an API after this many seconds
SLOW_THRESHOLD_MS = int(os.getenv("SLOW_THRESHOLD_MS", "1000"))   # slower than this = SLOW
