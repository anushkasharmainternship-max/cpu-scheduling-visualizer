"""Activity logging: every menu action, input source, result and error
is written with a timestamp to logs/activity.log."""
import logging
import os

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "activity.log")


def get_logger(name="osim"):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    os.makedirs(LOG_DIR, exist_ok=True)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                           "%Y-%m-%d %H:%M:%S"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def tail(n=20):
    try:
        with open(LOG_FILE, encoding="utf-8") as f:
            return f.readlines()[-n:]
    except FileNotFoundError:
        return []
