import hashlib
from database.connection import get_db
from database.models import AgentLog


def log_action(agent_name: str, workflow: str, task: str,
               input_text: str, output_text: str, model: str = "") -> AgentLog:
    db          = get_db()
    input_hash  = hashlib.sha256(input_text.encode()).hexdigest()
    output_hash = hashlib.sha256(output_text.encode()).hexdigest()

    obj = AgentLog(
        agent_name       = agent_name,
        workflow         = workflow,
        task_description = task,
        input_hash       = input_hash,
        output_text      = output_text,
        output_hash      = output_hash,
        model_used       = model,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_recent_logs(agent_name: str = None, limit: int = 20) -> list[AgentLog]:
    db = get_db()
    q  = db.query(AgentLog)
    if agent_name:
        q = q.filter(AgentLog.agent_name == agent_name)
    return q.order_by(AgentLog.created_at.desc()).limit(limit).all()
