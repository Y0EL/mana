"""
WebSocket Event Bridge — stream CrewAI agent events ke frontend secara realtime.
"""
import json
import asyncio
import threading
from datetime import datetime
from typing import Set, Optional
from fastapi import WebSocket, WebSocketDisconnect

_clients: Set[WebSocket] = set()
_hooks_attached = False
_main_loop: Optional[asyncio.AbstractEventLoop] = None

# Track agent yang sedang aktif per-thread (untuk attribut LLM events)
_current_agent: dict = {}  # thread_id → agent_role


async def register(ws: WebSocket):
    global _main_loop
    _main_loop = asyncio.get_event_loop()
    await ws.accept()
    _clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        _clients.discard(ws)


async def _broadcast(payload: dict):
    dead = set()
    for ws in list(_clients):
        try:
            await ws.send_text(json.dumps(payload, ensure_ascii=False))
        except Exception:
            dead.add(ws)
    _clients.difference_update(dead)


_worker_redis = None


def _get_worker_redis():
    """Lazy-init Redis client for Celery worker fallback (sync)."""
    global _worker_redis
    if _worker_redis is None:
        try:
            import redis as _redis_lib, os as _os
            _worker_redis = _redis_lib.Redis.from_url(
                _os.getenv("REDIS_URL", "redis://localhost:6379/0"),
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
        except Exception:
            _worker_redis = False
    return _worker_redis if _worker_redis else None


def broadcast_sync(payload: dict):
    if _main_loop and _main_loop.is_running():
        asyncio.run_coroutine_threadsafe(_broadcast(payload), _main_loop)
    else:
        # No FastAPI event loop (e.g., Celery worker) — publish via Redis pub/sub
        r = _get_worker_redis()
        if r:
            try:
                r.publish("gsp_events", json.dumps(payload, ensure_ascii=False))
            except Exception:
                pass
        else:
            # Last resort: try to get any running loop
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.run_coroutine_threadsafe(_broadcast(payload), loop)
            except Exception:
                pass


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _clean(text: str, max_len: int = 1200) -> str:
    if not text:
        return ""
    text = str(text).strip()
    if len(text) > max_len:
        text = text[:max_len] + f"\n\n... [+{len(text)-max_len} karakter lagi]"
    return text


def _thread_id() -> int:
    return threading.current_thread().ident or 0


def get_current_agent() -> str:
    """Return the role of the agent currently active on this thread (for db_tool.py)."""
    return _current_agent.get(_thread_id(), "Unknown")


def attach_crewai_hooks():
    global _hooks_attached
    if _hooks_attached:
        return True
    _hooks_attached = True
    try:
        from crewai.events import crewai_event_bus
        from crewai.events.types.agent_events import (
            AgentExecutionStartedEvent,
            AgentExecutionCompletedEvent,
        )
        from crewai.events.types.task_events import (
            TaskStartedEvent,
            TaskCompletedEvent,
        )
        from crewai.events.types.tool_usage_events import (
            ToolUsageStartedEvent,
            ToolUsageFinishedEvent,
        )

        # ── Agent start/done ─────────────────────────────────────────────
        @crewai_event_bus.on(AgentExecutionStartedEvent)
        def on_agent_start(source, event):
            role = getattr(event.agent, "role", "Unknown")
            # Track agent per thread untuk LLM attribution
            _current_agent[_thread_id()] = role
            broadcast_sync({
                "type":      "agent_start",
                "agent":     role,
                "task":      _clean(getattr(event.task, "description", ""), 200),
                "timestamp": _now(),
            })

        @crewai_event_bus.on(AgentExecutionCompletedEvent)
        def on_agent_done(source, event):
            role = getattr(event.agent, "role", "Unknown")
            broadcast_sync({
                "type":      "agent_done",
                "agent":     role,
                "output":    str(getattr(event, "output", "")),
                "timestamp": _now(),
            })

        # ── Task start/done ──────────────────────────────────────────────
        @crewai_event_bus.on(TaskStartedEvent)
        def on_task_start(source, event):
            agent_obj = getattr(event.task, "agent", None)
            role = getattr(agent_obj, "role", None) or _current_agent.get(_thread_id(), "Unknown")
            broadcast_sync({
                "type":      "task_start",
                "task":      _clean(getattr(event.task, "description", ""), 200),
                "agent":     role,
                "timestamp": _now(),
            })

        @crewai_event_bus.on(TaskCompletedEvent)
        def on_task_done(source, event):
            agent_obj = getattr(event.task, "agent", None)
            role = getattr(agent_obj, "role", None) or _current_agent.get(_thread_id(), "Unknown")
            broadcast_sync({
                "type":      "task_done",
                "task":      _clean(getattr(event.task, "description", ""), 100),
                "output":    _clean(getattr(event, "output", "")),
                "agent":     role,
                "timestamp": _now(),
            })

        # ── Tool start/done ──────────────────────────────────────────────
        @crewai_event_bus.on(ToolUsageStartedEvent)
        def on_tool_start(source, event):
            role = (getattr(event, "agent_role", None)
                    or _current_agent.get(_thread_id(), "Unknown"))
            broadcast_sync({
                "type":      "tool_start",
                "agent":     role,
                "tool":      getattr(event, "tool_name", ""),
                "input":     _clean(str(getattr(event, "tool_args",
                                            getattr(event, "tool_input", ""))), 300),
                "timestamp": _now(),
            })

        @crewai_event_bus.on(ToolUsageFinishedEvent)
        def on_tool_done(source, event):
            role = (getattr(event, "agent_role", None)
                    or _current_agent.get(_thread_id(), "Unknown"))
            broadcast_sync({
                "type":      "tool_done",
                "agent":     role,
                "tool":      getattr(event, "tool_name", ""),
                "output":    str(getattr(event, "output", "")),
                "timestamp": _now(),
            })

        # ── LLM reply — pakai thread-local agent tracking ────────────────
        from crewai.events.types.llm_events import LLMCallCompletedEvent

        @crewai_event_bus.on(LLMCallCompletedEvent)
        def on_llm_done(source, event):
            # Coba berbagai field name yang mungkin ada
            role = (getattr(event, "agent_role", None)
                    or getattr(event, "from_agent", None)
                    or getattr(event, "agent_key", None)
                    or _current_agent.get(_thread_id(), "Unknown"))

            resp = getattr(event, "response", None)
            if resp is None:
                return
            text = ""
            if isinstance(resp, str):
                text = resp
            elif hasattr(resp, "choices") and resp.choices:
                msg  = resp.choices[0].message
                text = getattr(msg, "content", "") or ""
            if not text.strip():
                return

            broadcast_sync({
                "type":      "llm_reply",
                "agent":     role,
                "output":    text.strip(),
                "timestamp": _now(),
            })

        # ── Reasoning events — catch Thought steps per agent ────────────
        try:
            from crewai.events.types.reasoning_events import AgentReasoningCompletedEvent

            @crewai_event_bus.on(AgentReasoningCompletedEvent)
            def on_reasoning_done(source, event):
                # crewai 1.14.3: fields are agent_role + plan
                role = (getattr(event, "agent_role", None)
                        or _current_agent.get(_thread_id(), "Unknown"))
                plan = (getattr(event, "plan", None)
                        or getattr(event, "reasoning", None)
                        or getattr(event, "thought", None)
                        or getattr(event, "output", None))
                if not plan:
                    return
                if role:
                    _current_agent[_thread_id()] = role
                broadcast_sync({
                    "type":      "llm_reply",
                    "agent":     role,
                    "output":    str(plan).strip(),
                    "timestamp": _now(),
                })
        except Exception:
            pass  # reasoning events mungkin tidak tersedia di semua versi

        # ── Wire entity emitter ──────────────────────────────────────────
        try:
            from tools._event_emitter import set_broadcast
            set_broadcast(broadcast_sync)
        except Exception as e:
            print(f"[ws_events] Entity emitter wire failed: {e}")

        return True
    except Exception as e:
        print(f"[ws_events] Hook failed: {e}")
        return False


async def redis_event_bridge():
    """
    Subscribe to Redis 'gsp_events' channel and forward all messages
    to connected WebSocket clients. Runs as an asyncio background task
    in the FastAPI process so Celery worker events reach the frontend.
    """
    import os
    url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(url, decode_responses=True)
        pubsub = r.pubsub()
        await pubsub.subscribe("gsp_events")
        print("[ws_events] Redis event bridge connected.")
        async for msg in pubsub.listen():
            if msg["type"] == "message":
                try:
                    payload = json.loads(msg["data"])
                    await _broadcast(payload)
                except Exception:
                    pass
    except Exception as e:
        print(f"[ws_events] Redis bridge unavailable: {e}")
