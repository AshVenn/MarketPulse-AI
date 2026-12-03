from uuid import UUID

from sqlalchemy import JSON, Column, Engine, String, Table, func, select

from ..news_repository import metadata
from .schemas import AgentRun, AgentRunItem, AgentRunPage

agent_runs = Table(
    "agent_runs", metadata,
    Column("run_id", String, primary_key=True),
    Column("ticker", String, nullable=False, index=True),
    Column("started_at", String, nullable=False, index=True),
    Column("result", JSON, nullable=False),
)


def save_run(engine: Engine, run: AgentRun) -> None:
    with engine.begin() as connection:
        connection.execute(agent_runs.insert().values(
            run_id=str(run.run_id), ticker=run.ticker, started_at=run.started_at.isoformat(timespec="microseconds"),
            result=run.model_dump(mode="json"),
        ))


def get_run(engine: Engine, run_id: UUID) -> AgentRun | None:
    with engine.connect() as connection:
        value = connection.execute(select(agent_runs.c.result).where(agent_runs.c.run_id == str(run_id))).scalar_one_or_none()
    return AgentRun.model_validate(value) if value is not None else None


def list_runs(engine: Engine, ticker: str | None, limit: int, offset: int) -> AgentRunPage:
    filters = [agent_runs.c.ticker == ticker] if ticker is not None else []
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN")
        total = connection.execute(select(func.count()).select_from(agent_runs).where(*filters)).scalar_one()
        rows = connection.execute(select(agent_runs.c.result).where(*filters)
                                  .order_by(agent_runs.c.started_at.desc(), agent_runs.c.run_id)
                                  .limit(limit).offset(offset)).scalars().all()
    return AgentRunPage(total=total, limit=limit, offset=offset, runs=[AgentRunItem.model_validate(row) for row in rows])
