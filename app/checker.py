"""Does ONE thing: call a URL and describe what happened. It never touches the database."""
import time

import requests

from app.config import REQUEST_TIMEOUT, SLOW_THRESHOLD_MS


def decide_status(status_code, response_time_ms, expected_status):
    """The rule for UP / SLOW / DOWN, kept as a tiny function so it is easy to test."""
    if status_code != expected_status:
        return "DOWN"
    if response_time_ms > SLOW_THRESHOLD_MS:
        return "SLOW"
    return "UP"


def _failed(error_message):
    return {"status": "DOWN", "status_code": None,
            "response_time_ms": None, "error": error_message}


def check_service(url, expected_status=200):
    start = time.time()
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.exceptions.Timeout:
        return _failed(f"Timed out after {REQUEST_TIMEOUT}s")
    except requests.exceptions.ConnectionError:
        return _failed("Could not connect (server down or DNS problem)")
    except requests.exceptions.RequestException as error:   # any other requests problem
        return _failed(str(error))

    response_time_ms = round((time.time() - start) * 1000, 2)
    status = decide_status(response.status_code, response_time_ms, expected_status)

    error = None
    if status == "DOWN":
        error = f"Expected status {expected_status}, got {response.status_code}"

    return {"status": status, "status_code": response.status_code,
            "response_time_ms": response_time_ms, "error": error}
