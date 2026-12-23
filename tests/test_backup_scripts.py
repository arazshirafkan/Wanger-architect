from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_backup_script_refuses_non_staging_environment() -> None:
    env = os.environ | {
        "PGHOST": "localhost",
        "PGDATABASE": "production",
        "PGUSER": "wanger",
        "BACKUP_DIR": "/tmp/wanger-backup-test",
        "BACKUP_PASSPHRASE_FILE": "/tmp/not-a-real-passphrase",
        "BACKUP_ENVIRONMENT": "production",
    }
    result = subprocess.run(
        ["bash", str(ROOT / "scripts" / "backup_postgres.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "only isolated staging databases" in result.stderr


def test_restore_script_refuses_non_staging_target() -> None:
    env = os.environ | {
        "PGHOST": "localhost",
        "PGDATABASE": "production",
        "PGUSER": "wanger",
        "BACKUP_PASSPHRASE_FILE": "/tmp/not-a-real-passphrase",
        "RESTORE_ENVIRONMENT": "production",
        "RESTORE_TARGET_LABEL": "production",
        "RESTORE_CONFIRM": "RESTORE_TO_EMPTY_STAGING_DATABASE",
    }
    result = subprocess.run(
        [
            "bash",
            str(ROOT / "scripts" / "restore_postgres.sh"),
            "/tmp/not-a-real-backup.gpg",
            "/tmp/not-a-real-backup.sha256",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "only an isolated staging restore target" in result.stderr


def test_backup_refuses_database_without_staging_identity() -> None:
    env = os.environ | {
        "APP_ENV": "staging",
        "PGHOST": "db.example.test",
        "PGDATABASE": "wanger_architect_prod",
        "PGUSER": "staging_role",
        "BACKUP_DIR": "/tmp/wanger-backup-test",
        "BACKUP_PASSPHRASE_FILE": "/tmp/not-a-real-passphrase",
        "BACKUP_ENVIRONMENT": "staging",
    }
    result = subprocess.run(
        ["bash", str(ROOT / "scripts" / "backup_postgres.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "database name must identify staging" in result.stderr


def test_restore_refuses_database_without_staging_identity() -> None:
    env = os.environ | {
        "APP_ENV": "staging",
        "PGHOST": "db.example.test",
        "PGDATABASE": "wanger_architect_prod_restore",
        "PGUSER": "staging_role",
        "BACKUP_PASSPHRASE_FILE": "/tmp/not-a-real-passphrase",
        "RESTORE_ENVIRONMENT": "staging",
        "RESTORE_TARGET_LABEL": "isolated-staging",
        "RESTORE_CONFIRM": "RESTORE_TO_EMPTY_STAGING_DATABASE",
    }
    result = subprocess.run(
        [
            "bash",
            str(ROOT / "scripts" / "restore_postgres.sh"),
            "/tmp/not-a-real-backup.gpg",
            "/tmp/not-a-real-backup.sha256",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "target name must identify staging" in result.stderr
