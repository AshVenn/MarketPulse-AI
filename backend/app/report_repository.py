from sqlalchemy import JSON, Boolean, Column, ForeignKey, String, Table, func, select

from .news_repository import metadata
from .report_schemas import Report, ReportItem, ReportPage

reports = Table(
    "reports", metadata,
    Column("report_id", String, primary_key=True),
    Column("run_id", String, ForeignKey("agent_runs.run_id"), nullable=False, index=True),
    Column("ticker", String, nullable=False, index=True),
    Column("created_at", String, nullable=False),
    Column("input_hash", String, index=True),
    Column("validated", Boolean, nullable=False),
    Column("result", JSON, nullable=False),
)


def cached_statement(run_id, input_hash):
    return (
        select(reports.c.result)
        .where(reports.c.run_id == str(run_id), reports.c.input_hash == input_hash, reports.c.validated.is_(True))
        .order_by(reports.c.created_at.desc(), reports.c.report_id)
        .limit(1)
    )


def find_report(engine, run_id, input_hash):
    with engine.connect() as connection:
        row = connection.execute(cached_statement(run_id, input_hash)).scalar_one_or_none()
    return Report.model_validate(row) if row else None


def save_report(engine, report, regenerate):
    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        validated = report.validation_status == "passed"
        if validated and not regenerate:
            row = connection.execute(cached_statement(report.run_id, report.input_hash)).scalar_one_or_none()
            if row is not None:
                return Report.model_validate(row)
        connection.execute(reports.insert().values(
            report_id=str(report.report_id), run_id=str(report.run_id), ticker=report.ticker,
            created_at=report.created_at.isoformat(), input_hash=report.input_hash,
            validated=validated, result=report.model_dump(mode="json"),
        ))
    return report


def get_report(engine, report_id):
    with engine.connect() as connection:
        row = connection.execute(select(reports.c.result).where(reports.c.report_id == str(report_id))).scalar_one_or_none()
    return Report.model_validate(row) if row else None


def list_reports(engine, ticker, limit, offset, language=None, validated=None, run_id=None,
                 analysis_mode=None, as_of_date=None, lookback_days=None):
    filters = [reports.c.ticker == ticker] if ticker else []
    if language is not None:
        filters.append(reports.c.result["language"].as_string() == language)
    if validated is not None:
        filters.append(reports.c.validated.is_(validated))
    if run_id is not None:
        filters.append(reports.c.run_id == str(run_id))
    if analysis_mode:
        filters.append(func.coalesce(reports.c.result["analysis_mode"].as_string(), "live") == analysis_mode)
    if as_of_date:
        filters.append(reports.c.result["as_of_date"].as_string() == as_of_date.isoformat())
    if lookback_days:
        filters.append(reports.c.result["lookback_days"].as_integer() == lookback_days)
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN")
        total = connection.execute(select(func.count()).select_from(reports).where(*filters)).scalar_one()
        statement = (select(reports.c.result).where(*filters)
                     .order_by(reports.c.created_at.desc(), reports.c.report_id).offset(offset).limit(limit))
        rows = connection.execute(statement).scalars().all()
    return ReportPage(total=total, limit=limit, offset=offset, reports=[ReportItem.model_validate(row) for row in rows])
