"""
Broadcast Registry — decouples tools/ from api/ to avoid circular imports.

Usage:
  ws_events.py  → calls set_broadcast(broadcast_sync) once at startup
  db_tool.py    → calls emit({...}) to push live events to frontend

Cross-process (Celery workers):
  emit() also publishes to Redis gsp_events channel.
  FastAPI's redis_event_bridge() subscribes and forwards to WebSocket clients.
"""
import json
import os

_broadcast_fn = None
_redis_client = None


def _get_redis():
    """Lazy-init Redis client (sync). Returns None if Redis unavailable."""
    global _redis_client
    if _redis_client is None:
        try:
            import redis as _redis_lib
            _redis_client = _redis_lib.Redis.from_url(
                os.getenv("REDIS_URL", "redis://localhost:6379/0"),
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
        except Exception:
            _redis_client = False   # mark as "tried and failed"
    return _redis_client if _redis_client else None


def set_broadcast(fn):
    """Register the in-process broadcast function. Called by ws_events.attach_crewai_hooks()."""
    global _broadcast_fn
    _broadcast_fn = fn


def publish_redis(payload: dict):
    """Publish payload to Redis gsp_events channel (cross-process delivery)."""
    r = _get_redis()
    if r:
        try:
            r.publish("gsp_events", json.dumps(payload, ensure_ascii=False))
        except Exception:
            pass


def emit(payload: dict):
    """
    Fire-and-forget: push payload to all connected WebSocket clients.
    In-process: calls broadcast_fn directly.
    Cross-process (Celery): publishes to Redis pub/sub.
    """
    if _broadcast_fn:
        try:
            _broadcast_fn(payload)
        except Exception:
            pass
    # Always publish to Redis so Celery worker events reach the WS bridge
    publish_redis(payload)
