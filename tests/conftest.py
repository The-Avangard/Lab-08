"""Shared pytest fixtures for the Flask application."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


# app.py initializes its database when imported. Use a disposable database for
# that import-time initialization so the tracked development database is safe.
_bootstrap_directory = TemporaryDirectory(prefix="lab07-pytest-bootstrap-")
_bootstrap_database = str(Path(_bootstrap_directory.name) / "bootstrap.sqlite")
_previous_database = os.environ.get("DATABASE")
os.environ["DATABASE"] = _bootstrap_database

try:
    from app import app as flask_app  # noqa: E402
    import models  # noqa: E402
finally:
    if _previous_database is None:
        os.environ.pop("DATABASE", None)
    else:
        os.environ["DATABASE"] = _previous_database


@pytest.fixture
def app(tmp_path):
    """Provide isolated Flask configuration without initializing a database."""
    original_database = flask_app.config["DATABASE"]
    original_testing = flask_app.config.get("TESTING", False)
    flask_app.config.update(
        TESTING=True,
        DATABASE=str(tmp_path / "test.sqlite"),
    )

    yield flask_app

    flask_app.config.update(
        DATABASE=original_database,
        TESTING=original_testing,
    )


@pytest.fixture
def client(app):
    """Provide a Flask test client backed by a fresh SQLite database."""
    with app.app_context():
        models.init_db()
    return app.test_client()
