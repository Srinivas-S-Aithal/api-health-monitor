"""FastAPI app: only defines the endpoints. The real work is in the other files."""
import logging
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from app import database
from app.config import CHECK_INTERVAL
from app.logging_config import setup_logging
from app.monitor import run_check
from app.scheduler import start_background_checks
from app.schemas import ServiceCreate

setup_logging()
logger = logging.getLogger("monitor")


@asynccontextmanager
async def lifespan(app):
    # runs once when the app starts
    database.init_db()
    stop_event = start_background_checks(CHECK_INTERVAL)
    logger.info("Monitor started. Checking every %s seconds", CHECK_INTERVAL)
    yield
    # runs once when the app stops
    stop_event.set()
    logger.info("Monitor stopped")


app = FastAPI(title="API Health Monitor", lifespan=lifespan)


def get_service_or_404(service_id):
    service = database.get_service(service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return service


@app.get("/health")
def health():
    """Health endpoint of the monitor itself (also handy as a first service to monitor)."""
    return {"status": "ok"}


@app.post("/services", status_code=201)
def add_service(service: ServiceCreate):
    try:
        service_id = database.add_service(service.name, str(service.url), service.expected_status)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="This URL is already being monitored")
    logger.info("Added service %s (%s)", service.name, service.url)
    return {"id": service_id, "name": service.name, "url": str(service.url)}


@app.get("/services")
def list_services():
    return database.get_all_services()


@app.delete("/services/{service_id}")
def delete_service(service_id: int):
    service = get_service_or_404(service_id)
    database.delete_service(service_id)
    logger.info("Deleted service %s", service["name"])
    return {"message": "Deleted"}


@app.post("/services/{service_id}/check")
def check_now(service_id: int):
    """Run a check right now instead of waiting for the scheduler."""
    service = get_service_or_404(service_id)
    return run_check(service)


@app.get("/services/{service_id}/history")
def history(service_id: int, limit: int = Query(20, ge=1, le=500)):
    get_service_or_404(service_id)
    return database.get_history(service_id, limit)


@app.get("/services/{service_id}/stats")
def stats(service_id: int):
    get_service_or_404(service_id)
    return database.get_stats(service_id)


@app.get("/status")
def overall_status():
    """One-glance view: latest status of every monitored service."""
    report = []
    for service in database.get_all_services():
        latest = database.get_latest_check(service["id"])
        report.append({
            "id": service["id"],
            "name": service["name"],
            "url": service["url"],
            "status": latest["status"] if latest else "UNKNOWN",
            "response_time_ms": latest["response_time_ms"] if latest else None,
            "last_checked": latest["checked_at"] if latest else None,
        })
    return report
