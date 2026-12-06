"""Glue code: run a check, save it, log it, and warn when the status changes."""
import logging

from app import database
from app.checker import check_service

logger = logging.getLogger("monitor")


def run_check(service):
    previous = database.get_latest_check(service["id"])

    result = check_service(service["url"], service["expected_status"])
    database.save_check(service["id"], result)

    logger.info("%s | %s | code=%s | %s ms",
                service["name"], result["status"],
                result["status_code"], result["response_time_ms"])

    # Only warn when something CHANGED, otherwise the log fills with noise
    if previous and previous["status"] != result["status"]:
        logger.warning("STATUS CHANGE: %s went %s -> %s (%s)",
                       service["name"], previous["status"], result["status"],
                       result["error"] or "ok")

    return result
