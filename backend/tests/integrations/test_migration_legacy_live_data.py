import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND_DIR / "src" / "adapters" / "database" / "alembic.ini"
PREVIOUS_REVISION = "9f3c1a7b2e10"


def _dsn(parsed, database: str) -> str:
    url = parsed.set(database=database)
    return url.render_as_string(hide_password=False).replace(
        "postgresql+asyncpg://", "postgresql://"
    )


def _alembic_env(parsed, database: str) -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "POSTGRES_HOST": str(parsed.host or "127.0.0.1"),
            "POSTGRES_DB_PORT": str(parsed.port or 5432),
            "POSTGRES_USER": str(parsed.username or "test"),
            "POSTGRES_PASSWORD": str(parsed.password or "test"),
            "POSTGRES_DB": database,
        }
    )
    return env


def _run_alembic(parsed, database: str, target: str) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(ALEMBIC_INI),
            "upgrade",
            target,
        ],
        cwd=BACKEND_DIR,
        env=_alembic_env(parsed, database),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_live_flow_migration_backfills_legacy_rows(postgres_url: str) -> None:
    parsed = make_url(postgres_url)
    source_db = parsed.database or "test"
    temp_db = f"migration_live_{uuid4().hex[:12]}"
    admin_dsn = _dsn(parsed, source_db)
    with psycopg.connect(admin_dsn, autocommit=True) as connection:
        connection.execute(
            sql.SQL("CREATE DATABASE {}").format(sql.Identifier(temp_db))
        )

    try:
        _run_alembic(parsed, temp_db, PREVIOUS_REVISION)

        user_id = uuid4()
        character_id = uuid4()
        channel_id = uuid4()
        overlay_id = uuid4()
        session_id = uuid4()
        trigger_follow_id = uuid4()
        trigger_paid_id = uuid4()
        follow_event_id = uuid4()
        paid_event_id = uuid4()
        with (
            psycopg.connect(_dsn(parsed, temp_db)) as connection,
            connection.transaction(),
        ):
            connection.execute(
                "INSERT INTO users (id, first_name, telegram_id) VALUES (%s, %s, %s)",
                (user_id, "Legacy", 991001),
            )
            connection.execute(
                """
                INSERT INTO characters (id, user_id, name, model_url)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    character_id,
                    user_id,
                    "Hero",
                    "https://cdn.example/model.glb",
                ),
            )
            connection.execute(
                """
                INSERT INTO live_channels
                    (id, user_id, platform, external_channel_id)
                VALUES (%s, %s, 'tiktok_live', 'legacy-channel')
                """,
                (channel_id, user_id),
            )
            connection.execute(
                """
                INSERT INTO overlays (id, user_id, character_id, token)
                VALUES (%s, %s, %s, %s)
                """,
                (overlay_id, user_id, character_id, "l" * 32),
            )
            connection.execute(
                """
                INSERT INTO stream_sessions
                    (id, user_id, channel_id, overlay_id, character_id, platform)
                VALUES (%s, %s, %s, %s, %s, 'tiktok_live')
                """,
                (
                    session_id,
                    user_id,
                    channel_id,
                    overlay_id,
                    character_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO live_triggers
                    (id, user_id, character_id, platform, event_type,
                     event_key, event_name, line, cooldown_seconds)
                VALUES
                    (%s, %s, %s, 'youtube', 'subscription', 'default',
                     'Follow', 'Welcome', 15),
                    (%s, %s, %s, 'youtube', 'paid_subscription', 'tier-1',
                     'Membership', 'Thanks', 0)
                """,
                (
                    trigger_follow_id,
                    user_id,
                    character_id,
                    trigger_paid_id,
                    user_id,
                    character_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO live_events
                    (id, session_id, platform, event_type, external_event_id,
                     event_key, event_name, status)
                VALUES
                    (%s, %s, 'youtube', 'subscription', 'legacy-1',
                     'default', 'Follow', 'played'),
                    (%s, %s, 'youtube', 'paid_subscription', 'legacy-2',
                     'tier-1', 'Membership', 'queued')
                """,
                (
                    follow_event_id,
                    session_id,
                    paid_event_id,
                    session_id,
                ),
            )

        _run_alembic(parsed, temp_db, "head")

        with psycopg.connect(_dsn(parsed, temp_db)) as connection:
            overlay_row = connection.execute(
                "SELECT channel_id, ingest_token_hash FROM overlays WHERE id = %s",
                (overlay_id,),
            ).fetchone()
            assert overlay_row == (channel_id, None)

            trigger_rows = connection.execute(
                """
                SELECT event_type::text, queue_ttl_seconds
                FROM live_triggers
                ORDER BY event_type::text
                """
            ).fetchall()
            assert trigger_rows == [("follow", 60), ("paid_follow", 60)]

            event_rows = connection.execute(
                """
                SELECT id, overlay_id, event_type::text, status::text
                FROM live_events
                ORDER BY external_event_id
                """
            ).fetchall()
            assert event_rows == [
                (follow_event_id, overlay_id, "follow", "ignored"),
                (paid_event_id, overlay_id, "paid_follow", "queued"),
            ]

            removed_columns = connection.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = 'live_events'
                  AND column_name IN ('session_id', 'trigger_id')
                """
            ).fetchall()
            assert removed_columns == []
            assert (
                connection.execute(
                    """
                    SELECT table_name FROM information_schema.tables
                    WHERE table_name = 'stream_sessions'
                    """
                ).fetchone()
                is None
            )
            assert (
                connection.execute(
                    """
                    SELECT typname FROM pg_type WHERE typname = 'stream_status'
                    """
                ).fetchone()
                is None
            )
            assert (
                connection.execute(
                    """
                    SELECT conname FROM pg_constraint
                    WHERE conname = 'uq_live_triggers_character_event'
                    """
                ).fetchone()
                is None
            )
            assert (
                connection.execute(
                    """
                    SELECT indexname FROM pg_indexes
                    WHERE tablename = 'user_refresh_tokens'
                      AND indexname = 'ix_user_refresh_tokens_expires_at'
                    """
                ).fetchone()
                is not None
            )
            assert (
                connection.execute(
                    """
                    SELECT conname FROM pg_constraint
                    WHERE conname = 'ck_live_events_amount_currency_pair'
                    """
                ).fetchone()
                is not None
            )
    finally:
        with psycopg.connect(admin_dsn, autocommit=True) as connection:
            connection.execute(
                """
                SELECT pg_terminate_backend(pid)
                FROM pg_stat_activity
                WHERE datname = %s AND pid <> pg_backend_pid()
                """,
                (temp_db,),
            )
            connection.execute(
                sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(temp_db))
            )
