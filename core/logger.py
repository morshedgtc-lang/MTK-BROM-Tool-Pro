import os
import sys
import threading
from datetime import datetime
from enum import IntEnum


class LogLevel(IntEnum):
    TRACE = 0
    DEBUG = 1
    INFO = 2
    WARNING = 3
    ERROR = 4
    FATAL = 5


LEVEL_NAMES = {
    LogLevel.TRACE: "TRACE",
    LogLevel.DEBUG: "DEBUG",
    LogLevel.INFO: "INFO",
    LogLevel.WARNING: "WARN",
    LogLevel.ERROR: "ERROR",
    LogLevel.FATAL: "FATAL",
}

LEVEL_COLORS = {
    LogLevel.TRACE: "\033[90m",
    LogLevel.DEBUG: "\033[37m",
    LogLevel.INFO: "\033[97m",
    LogLevel.WARNING: "\033[93m",
    LogLevel.ERROR: "\033[91m",
    LogLevel.FATAL: "\033[91;1m",
}

RESET = "\033[0m"

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")


class BromLogger:
    _instance = None
    _lock = threading.Lock()

    def __init__(self):
        self._ring = []
        self._ring_max = 500
        self._min_level = LogLevel.DEBUG
        os.makedirs(LOG_DIR, exist_ok=True)
        self._log_file = os.path.join(LOG_DIR, f"brom_{datetime.now().strftime('%Y%m%d')}.log")
        self._file = open(self._log_file, "a", encoding="utf-8")

    @classmethod
    def get(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def set_level(self, level: LogLevel):
        self._min_level = level

    def _write(self, level: LogLevel, tag: str, msg: str):
        if level < self._min_level:
            return
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        level_name = LEVEL_NAMES.get(level, "????")
        line = f"[{ts}] [{level_name}] [{tag}] {msg}"

        with self._lock:
            self._ring.append(line)
            if len(self._ring) > self._ring_max:
                self._ring.pop(0)
            try:
                self._file.write(line + "\n")
                self._file.flush()
            except Exception:
                pass

        if sys.stderr.isatty():
            color = LEVEL_COLORS.get(level, RESET)
            print(f"{color}{line}{RESET}", file=sys.stderr)

    def trace(self, tag: str, msg: str): self._write(LogLevel.TRACE, tag, msg)
    def debug(self, tag: str, msg: str): self._write(LogLevel.DEBUG, tag, msg)
    def info(self, tag: str, msg: str): self._write(LogLevel.INFO, tag, msg)
    def warn(self, tag: str, msg: str): self._write(LogLevel.WARNING, tag, msg)
    def error(self, tag: str, msg: str): self._write(LogLevel.ERROR, tag, msg)
    def fatal(self, tag: str, msg: str): self._write(LogLevel.FATAL, tag, msg)

    def get_recent(self, limit: int = 100) -> list:
        with self._lock:
            return list(self._ring[-limit:])

    def close(self):
        try:
            self._file.close()
        except Exception:
            pass


log = BromLogger.get()
