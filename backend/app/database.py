import logging
import sqlite3
from contextlib import closing

from sqlalchemy import URL, create_engine, event
from sqlalchemy.pool import NullPool

from .agents.repository import agent_runs
from .news_repository import articles, historical_metadata, metadata, observations
from .report_repository import reports
from .sentiment_repository import attempts

logger = logging.getLogger(__name__)


def enable_foreign_keys(
    connection, _
):
    with closing(connection.cursor()) as cursor:
        cursor.execute("PRAGMA foreign_keys = ON")


def initialize_database(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(URL.create("sqlite", database=str(path)), poolclass=NullPool)
    event.listen(engine, "connect", enable_foreign_keys)
    with engine.connect() as connection:
        connection = connection.execution_options(isolation_level="AUTOCOMMIT")
        journal_mode = connection.exec_driver_sql("PRAGMA journal_mode = WAL").scalar_one()
        if journal_mode != "wal":
            raise RuntimeError(f"Could not enable WAL for the SQLite database at {path}")
    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        metadata.create_all(connection, tables=[articles, observations, attempts, agent_runs, reports, historical_metadata])
    logger.info("Initialized SQLite database at %s", path)
    return engine
