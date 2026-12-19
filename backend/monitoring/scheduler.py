"""Background daily monitoring scheduler (default 8:00 AM IST) and standalone worker."""

from __future__ import annotations

import argparse
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config
from backend.database.mongo import get_db
from backend.monitoring.change_detector import filter_new_notices
from backend.monitoring.notification_service import save_verified_notifications
from backend.monitoring.source_monitor import OFFICIAL_SOURCES, fetch_source_notices
from backend.utils.serializers import serialize_doc

logger = logging.getLogger(__name__)

_scheduler: Optional[BackgroundScheduler] = None
_monitoring_enabled: bool = Config.ENABLE_MONITORING_SCHEDULER


def is_monitoring_enabled() -> bool:
    """Return whether automated daily monitoring is enabled."""
    return _monitoring_enabled


def set_monitoring_enabled(enabled: bool) -> bool:
    """Enable or disable the background monitoring schedule."""
    global _monitoring_enabled
    _monitoring_enabled = bool(enabled)
    if _scheduler is not None:
        job = _scheduler.get_job("daily_gov_monitor")
        if job is not None:
            if _monitoring_enabled:
                job.resume()
            else:
                job.pause()
    return _monitoring_enabled


def run_monitoring_cycle(triggered_by: str = "scheduler", force: bool = False) -> dict[str, Any]:
    """Execute one full check across all permitted official government portals."""
    if not _monitoring_enabled and not force:
        return {
            "status": "skipped",
            "reason": "Monitoring is currently disabled.",
            "triggered_by": triggered_by,
        }

    db = get_db()
    started_at = datetime.now(timezone.utc)
    source_results: list[dict[str, Any]] = []
    collected_notices: list[dict[str, Any]] = []
    failed_sources: list[dict[str, Any]] = []

    for src in OFFICIAL_SOURCES:
        result = fetch_source_notices(src)
        source_results.append(
            {
                "source_id": result["source_id"],
                "source_name": result["source_name"],
                "source_url": result["source_url"],
                "status": result["status"],
                "notices_found": len(result["notices"]),
                "error": result["error"],
                "checked_at": result["checked_at"],
            }
        )
        if result["status"] == "success":
            collected_notices.extend(result["notices"])
        else:
            failed_sources.append(
                {
                    "source_id": result["source_id"],
                    "source_url": result["source_url"],
                    "status": result["status"],
                    "error": result["error"],
                }
            )

    new_notices = filter_new_notices(db, collected_notices)
    saved_updates = save_verified_notifications(db, new_notices) if new_notices else []
    finished_at = datetime.now(timezone.utc)

    overall_status = "success" if len(failed_sources) < len(OFFICIAL_SOURCES) else "failed"
    log_entry = {
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": round((finished_at - started_at).total_seconds(), 2),
        "triggered_by": triggered_by,
        "status": overall_status,
        "sources_checked": len(OFFICIAL_SOURCES),
        "total_notices_scanned": len(collected_notices),
        "new_updates_detected": len(saved_updates),
        "failed_checks_count": len(failed_sources),
        "source_results": source_results,
        "failed_sources": failed_sources,
    }
    res = db.monitoring_logs.insert_one(log_entry)
    log_entry["_id"] = res.inserted_id

    return {
        "log": serialize_doc(log_entry),
        "new_updates": saved_updates,
    }


def start_monitoring_scheduler() -> Optional[BackgroundScheduler]:
    """Start APScheduler background job for 8:00 AM IST daily source checks."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        return _scheduler

    tz = pytz.timezone(Config.MONITOR_TIMEZONE)
    scheduler = BackgroundScheduler(timezone=tz)
    trigger = CronTrigger(
        hour=Config.MONITOR_CRON_HOUR,
        minute=Config.MONITOR_CRON_MINUTE,
        timezone=tz,
    )
    scheduler.add_job(
        run_monitoring_cycle,
        trigger=trigger,
        id="daily_gov_monitor",
        kwargs={"triggered_by": "daily_8am_ist_cron", "force": False},
        replace_existing=True,
    )
    scheduler.start()
    if not _monitoring_enabled:
        job = scheduler.get_job("daily_gov_monitor")
        if job:
            job.pause()

    _scheduler = scheduler
    logger.info(
        "Started KrishiAI government monitoring scheduler (%02d:%02d %s, enabled=%s).",
        Config.MONITOR_CRON_HOUR,
        Config.MONITOR_CRON_MINUTE,
        Config.MONITOR_TIMEZONE,
        _monitoring_enabled,
    )
    return _scheduler


def get_monitoring_status() -> dict[str, Any]:
    """Return last run, next scheduled run, enabled state, and recent log summary."""
    db = get_db()
    last_log = db.monitoring_logs.find_one(sort=[("started_at", -1)])
    last_success = db.monitoring_logs.find_one({"status": "success"}, sort=[("started_at", -1)])

    next_run = None
    if _scheduler is not None:
        job = _scheduler.get_job("daily_gov_monitor")
        if job and job.next_run_time:
            next_run = job.next_run_time.isoformat()

    return {
        "enabled": _monitoring_enabled,
        "schedule": f"{Config.MONITOR_CRON_HOUR:02d}:{Config.MONITOR_CRON_MINUTE:02d} {Config.MONITOR_TIMEZONE}",
        "next_scheduled_run": next_run,
        "last_run": serialize_doc(last_log) if last_log else None,
        "last_successful_run": serialize_doc(last_success) if last_success else None,
        "monitored_sources": OFFICIAL_SOURCES,
        "total_notifications": db.government_notifications.count_documents({}),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KrishiAI standalone government source monitor worker")
    parser.add_argument("--run-once", action="store_true", help="Run one monitoring cycle and exit.")
    parser.add_argument("--worker", action="store_true", help="Run continuous background worker.")
    args = parser.parse_args()

    if args.run_once:
        out = run_monitoring_cycle(triggered_by="standalone_cli", force=True)
        print(out)
    else:
        start_monitoring_scheduler()
        print("KrishiAI standalone monitoring worker active. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            if _scheduler:
                _scheduler.shutdown()
