import argparse
from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def resolve_database_path(value):
    path = Path(value)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


def configured_database_path():
    return resolve_database_path(
        os.environ.get("DATABASE", str(PROJECT_ROOT / "db.sqlite"))
    )


def timestamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def assert_healthy_database(connection):
    results = [row[0] for row in connection.execute("PRAGMA integrity_check")]
    if results != ["ok"]:
        raise sqlite3.DatabaseError(
            "SQLite integrity check failed: " + "; ".join(results)
        )


def copy_database(source_path, destination_path):
    with closing(sqlite3.connect(source_path, timeout=30)) as source:
        with closing(sqlite3.connect(destination_path, timeout=30)) as destination:
            source.backup(destination)
            assert_healthy_database(destination)


def create_backup(database_path, destination_path):
    database_path = database_path.resolve()
    destination_path = destination_path.resolve()

    if not database_path.is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")
    if database_path == destination_path:
        raise ValueError("Backup destination must differ from the live database.")
    if destination_path.exists():
        raise FileExistsError(f"Backup already exists: {destination_path}")

    destination_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        copy_database(database_path, destination_path)
    except Exception:
        destination_path.unlink(missing_ok=True)
        raise

    return destination_path


def default_backup_path(database_path, prefix="avangard"):
    filename = f"{prefix}-{timestamp()}.sqlite3"
    return database_path.parent / "backups" / filename


def backup_command(args):
    database_path = resolve_database_path(args.database)
    destination_path = (
        Path(args.output).resolve()
        if args.output
        else default_backup_path(database_path)
    )
    result = create_backup(database_path, destination_path)
    print(f"Backup created: {result}")


def restore_command(args):
    database_path = resolve_database_path(args.database)
    backup_path = Path(args.backup).resolve()

    if not backup_path.is_file():
        raise FileNotFoundError(f"Backup not found: {backup_path}")
    if database_path == backup_path:
        raise ValueError("Backup file and live database path must differ.")

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(backup_path, timeout=30)) as backup:
        assert_healthy_database(backup)

    safety_backup = None
    if database_path.is_file():
        safety_backup = create_backup(
            database_path,
            default_backup_path(database_path, prefix="pre-restore"),
        )

    temporary_path = database_path.with_name(
        f".{database_path.name}.{timestamp()}.restore"
    )
    try:
        copy_database(backup_path, temporary_path)
        for suffix in ("-wal", "-shm"):
            Path(f"{database_path}{suffix}").unlink(missing_ok=True)
        os.replace(temporary_path, database_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"Database restored from: {backup_path}")
    if safety_backup:
        print(f"Previous database saved to: {safety_backup}")


def build_parser():
    parser = argparse.ArgumentParser(
        description="Back up or restore the AVANGARD SHOP SQLite database."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    backup_parser = subparsers.add_parser(
        "backup", help="create a consistent backup in the data volume"
    )
    backup_parser.add_argument(
        "--database",
        default=str(configured_database_path()),
        help="database file path (defaults to the DATABASE environment variable)",
    )
    backup_parser.add_argument(
        "--output",
        help="optional destination path; defaults to data/backups with a UTC timestamp",
    )
    backup_parser.set_defaults(handler=backup_command)

    restore_parser = subparsers.add_parser(
        "restore", help="restore a database from a valid backup"
    )
    restore_parser.add_argument("backup", help="path to the backup SQLite file")
    restore_parser.add_argument(
        "--database",
        default=str(configured_database_path()),
        help="live database file path (defaults to the DATABASE environment variable)",
    )
    restore_parser.set_defaults(handler=restore_command)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.handler(args)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Database operation failed: {error}\n")


if __name__ == "__main__":
    main()