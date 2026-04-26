"""
Celery App — distributed task queue for parallel expo crawl tasks.
Broker & backend: Redis (via Docker).
Workers: celery -A celery_app worker -l info -c 4
"""
import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "gsp_intel",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["tasks.crawl_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,   # satu task per worker (LLM calls berat)
    result_expires=3600,
    worker_redirect_stdouts=False,  # keep stdout clean for logging
)
