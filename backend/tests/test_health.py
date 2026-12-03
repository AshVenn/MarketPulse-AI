from fastapi.testclient import TestClient

from backend.app.config import PROJECT_ROOT, Settings
from backend.app.main import create_app


def test_health_and_swagger(tmp_path):
    database_path = tmp_path / "marketpulse.sqlite3"
    settings = Settings(_env_file=None, database_path=database_path)

    with TestClient(create_app(settings)) as client:
        health = client.get("/health")
        docs = client.get("/docs")
        schema = client.get("/openapi.json")

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert docs.status_code == 200
    assert "SwaggerUIBundle" in docs.text
    assert schema.status_code == 200
    assert "get" in schema.json()["paths"]["/health"]
    assert database_path.is_file()


def test_health_allows_only_configured_origins(tmp_path):
    origin = "http://localhost:3000"
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "cors.sqlite3",
        cors_origins=[origin],
    )

    with TestClient(create_app(settings)) as client:
        allowed = client.get("/health", headers={"Origin": origin})
        unlisted = client.get("/health", headers={"Origin": "https://example.invalid"})

    assert allowed.headers["access-control-allow-origin"] == origin
    assert "access-control-allow-origin" not in unlisted.headers


def test_settings_load_dotenv_and_prefer_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("MARKETPULSE_DATABASE_PATH", raising=False)
    monkeypatch.delenv("MARKETPULSE_CORS_ORIGINS", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "MARKETPULSE_DATABASE_PATH=data/from-dotenv.sqlite3\n"
        "MARKETPULSE_CORS_ORIGINS='[\"http://localhost:4000\"]'\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)
    assert settings.database_path == PROJECT_ROOT / "data" / "from-dotenv.sqlite3"
    assert settings.cors_origins == ["http://localhost:4000"]

    override_path = tmp_path / "override.sqlite3"
    monkeypatch.setenv("MARKETPULSE_DATABASE_PATH", str(override_path))
    assert Settings(_env_file=env_file).database_path == override_path
