import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

from app import logging_config
from app.errors import unexpected_error_handler
from app.middleware import AuthenticationMiddleware, LoggingMiddleware


def test_request_and_application_logs_share_a_file(tmp_path):
    @asynccontextmanager
    async def lifespan(app):
        with logging_config.configure_logging(tmp_path):
            yield

    app = FastAPI(lifespan=lifespan, exception_handlers={Exception: unexpected_error_handler})
    app.state.settings = None
    app.state.tokens = None
    app.add_middleware(AuthenticationMiddleware)
    app.add_middleware(LoggingMiddleware)

    @app.get("/ok")
    async def ok():
        return Response(status_code=204)

    @app.get("/error")
    async def error():
        raise RuntimeError("application error")

    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/ok?secret=hidden").status_code == 204
        assert client.get("/api/v1/users/me").status_code == 401
        assert client.get("/error").status_code == 500

    records = (tmp_path / "app.log").read_text(encoding="utf-8")
    assert "GET '/ok' status=204 duration_ms=" in records
    assert "GET '/api/v1/users/me' status=401" in records
    assert "GET '/error' status=500" in records
    assert "Unhandled error on GET /error" in records
    assert "RuntimeError: application error" in records
    assert "secret=hidden" not in records


def test_log_rotation_keeps_five_files_and_reopens_in_append_mode(tmp_path, monkeypatch):
    monkeypatch.setattr(logging_config, "LOG_MAX_BYTES", 128)
    logger = logging.getLogger("app.test")

    with logging_config.configure_logging(tmp_path):
        for index in range(10):
            logger.info("record %d %s", index, "x" * 20)

    assert {path.name for path in tmp_path.iterdir()} == {
        "app.log",
        "app.log.1",
        "app.log.2",
        "app.log.3",
        "app.log.4",
    }
    active_file = tmp_path / "app.log"
    previous_records = active_file.read_text(encoding="utf-8")
    assert "record 9" in previous_records
    assert "record 5" in (tmp_path / "app.log.4").read_text(encoding="utf-8")
    monkeypatch.setattr(logging_config, "LOG_MAX_BYTES", 1024)
    with logging_config.configure_logging(tmp_path):
        logger.info("after restart")
    records = active_file.read_text(encoding="utf-8")
    assert records.startswith(previous_records)
    assert "after restart" in records
