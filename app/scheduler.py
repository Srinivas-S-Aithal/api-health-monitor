"""Runs checks for every service automatically, in a background thread."""
import logging
import threading

from app import database
from app.monitor import run_check

logger = logging.getLogger("monitor")


def start_background_checks(interval_seconds):
    stop_event = threading.Event()

    def loop():
        while not stop_event.is_set():
            for service in database.get_all_services():
                try:
                    run_check(service)
                except Exception:
                    # One bad service must never kill the whole loop
                    logger.exception("Unexpected error while checking %s", service["name"])
            stop_event.wait(interval_seconds)   # sleeps, but wakes up instantly on stop

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    return stop_event
