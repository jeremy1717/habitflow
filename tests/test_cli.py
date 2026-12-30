"""Tests for the ``habitflow`` command-line entry point."""

import uvicorn
import pytest

from habitflow import __version__, cli


def test_parser_defaults():
    args = cli.build_parser().parse_args([])
    assert args.host is None
    assert args.port is None
    assert args.db is None


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--version"])
    assert excinfo.value.code == 0
    assert f"habitflow {__version__}" in capsys.readouterr().out


def test_help_flag(capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--help"])
    assert excinfo.value.code == 0
    output = capsys.readouterr().out
    assert "--host" in output
    assert "--port" in output
    assert "--db" in output


@pytest.mark.parametrize("raw", ["0", "65536", "abc"])
def test_invalid_port_argument(raw):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--port", raw])
    assert excinfo.value.code == 2


def test_main_starts_server_with_cli_options(tmp_path, monkeypatch, capsys):
    captured = {}
    sentinel = object()

    def fake_create_app(*, database_path):
        captured["database_path"] = database_path
        return sentinel

    def fake_run(app, host, port, log_level):
        captured.update(app=app, host=host, port=port, log_level=log_level)

    monkeypatch.setattr(cli, "create_app", fake_create_app)
    monkeypatch.setattr(uvicorn, "run", fake_run)
    for name in ("HABITFLOW_HOST", "HABITFLOW_PORT", "HABITFLOW_DB", "HABITFLOW_HOME"):
        monkeypatch.delenv(name, raising=False)

    db_path = tmp_path / "custom.db"
    exit_code = cli.main(["--db", str(db_path), "--host", "0.0.0.0", "--port", "8123"])

    assert exit_code == 0
    assert captured == {
        "database_path": db_path,
        "app": sentinel,
        "host": "0.0.0.0",
        "port": 8123,
        "log_level": "info",
    }
    assert "http://127.0.0.1:8123" in capsys.readouterr().out


def test_main_uses_environment_defaults(tmp_path, monkeypatch, capsys):
    captured = {}

    def fake_create_app(*, database_path):
        captured["database_path"] = database_path
        return object()

    def fake_run(app, host, port, log_level):
        captured.update(host=host, port=port)

    monkeypatch.setattr(cli, "create_app", fake_create_app)
    monkeypatch.setattr(uvicorn, "run", fake_run)
    monkeypatch.setenv("HABITFLOW_HOST", "127.0.0.2")
    monkeypatch.setenv("HABITFLOW_PORT", "9100")
    monkeypatch.setenv("HABITFLOW_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("HABITFLOW_DB", raising=False)

    assert cli.main([]) == 0
    assert captured["host"] == "127.0.0.2"
    assert captured["port"] == 9100
    assert captured["database_path"] == tmp_path / "home" / "habitflow.db"
    assert "http://127.0.0.2:9100" in capsys.readouterr().out


def test_main_reports_invalid_environment_port(monkeypatch, capsys):
    monkeypatch.setenv("HABITFLOW_PORT", "not-a-port")
    assert cli.main([]) == 2
    assert "HABITFLOW_PORT" in capsys.readouterr().err
