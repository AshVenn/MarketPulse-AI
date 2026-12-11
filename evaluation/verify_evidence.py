"""Verify that every historical row and tracked screenshot remains intact."""

from contextlib import closing
from hashlib import sha256
from subprocess import check_output

from .common import DATABASE, RESULTS, ROOT, SOURCE, readonly, write_json

TABLES = ("articles", "article_observations", "sentiment_predictions", "agent_runs", "reports")


def main():
    with closing(readonly(SOURCE)) as original, closing(readonly(DATABASE)) as evaluation:
        databases = {}
        for label, db in (("phase6", original), ("phase7", evaluation)):
            integrity = [row[0] for row in db.execute("PRAGMA integrity_check")]
            foreign_keys = list(db.execute("PRAGMA foreign_key_check"))
            assert integrity == ["ok"] and not foreign_keys
            databases[label] = {"integrity": integrity, "foreign_key_violations": len(foreign_keys)}
        counts = {}
        for table in TABLES:
            source_rows = set(original.execute(f"SELECT * FROM {table}"))
            evaluation_rows = set(evaluation.execute(f"SELECT * FROM {table}"))
            assert source_rows <= evaluation_rows, f"Historical rows differed in {table}"
            counts[table] = {"preserved": len(source_rows), "evaluation_total": len(evaluation_rows)}
    paths = check_output(["git", "ls-tree", "-r", "--name-only", "HEAD", "docs/rapport/captures"], cwd=ROOT)
    screenshots = paths.decode("utf-8").splitlines()
    for name in screenshots:
        expected = check_output(["git", "show", f"HEAD:{name}"], cwd=ROOT)
        assert (ROOT / name).read_bytes() == expected, f"Screenshot changed: {name}"
    wal = SOURCE.with_name(SOURCE.name + "-wal")
    details = {"databases": databases, "historical_rows": counts, "screenshots_preserved": len(screenshots),
               "phase6_db_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
               "phase6_wal_bytes": wal.stat().st_size if wal.exists() else 0}
    write_json(RESULTS / "evidence_integrity.json", details)
    print(details)


if __name__ == "__main__":
    main()
