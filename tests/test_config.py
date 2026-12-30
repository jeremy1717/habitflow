"""Tests for configuration defaults and environment overrides."""

import os
from pathlib import Path
from unittest import mock

import pytest

from habitflow.config import DEFAULT_HOST, DEFAULT_PORT, Settings, default_data_dir, default_database_path


def test_home_override_sets_data_dir(tmp_path):
    home = str(tmp_path / "custom-home")
    with mock.patch.dict(os.environ, {"HABITFLOW_HOME": home}, clear=True):
        assert default_data_dir() == Path(home)
        assert default_database_path() == Path(home) / "habitflow.db"


def test_database_path_override_wins(tmp_path):
    db_file = str(tmp_path / "elsewhere" / "my.db")
    with mock.patch.dict(os.environ, {"HABITFLOW_HOME": str(tmp_path / "home"), "HABITFLOW_DB": db_file}):
        assert default_database_path() == Path(db_file)


def test_default_path_ends_with_database_name(tmp_path):
    with mock.patch.dict(os.environ, {"HABITFLOW_HOME": str(tmp_path / "home")}, clear=True):
        assert default_database_path().name == "habitflow.db"


def test_settings_defaults(tmp_path):
    with mock.patch.dict(os.environ, {"HABITFLOW_HOME": str(tmp_path / "home")}, clear=True):
        settings = Settings.from_env()
        assert settings.host == DEFAULT_HOST
        assert settings.port == DEFAULT_PORT
        assert settings.database_path == tmp_path / "home" / "habitflow.db"


def test_settings_from_environment(tmp_path):
    env = {
        "HABITFLOW_HOST": "0.0.0.0",
        "HABITFLOW_PORT": "9001",
        "HABITFLOW_DB": str(tmp_path / "app.db"),
    }
    with mock.patch.dict(os.environ, env, clear=True):
        settings = Settings.from_env()
        assert settings.host == "0.0.0.0"
        assert settings.port == 9001
        assert settings.database_path == tmp_path / "app.db"


@pytest.mark.parametrize("raw", ["abc", "0", "-1", "65536", "80.5", ""])
def test_settings_rejects_invalid_port(raw):
    with mock.patch.dict(os.environ, {"HABITFLOW_PORT": raw}, clear=True):
        with pytest.raises(ValueError):
            Settings.from_env()


def test_empty_host_falls_back_to_default(tmp_path):
    with mock.patch.dict(os.environ, {"HABITFLOW_HOST": "   ", "HABITFLOW_HOME": str(tmp_path)}, clear=True):
        assert Settings.from_env().host == DEFAULT_HOST
