import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import make_url


ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_URL_ENV = "WHATSAPP_RECONCILIATION_TEST_DATABASE_URL"
FRESH_DATABASE_URL_ENV = "WHATSAPP_RECONCILIATION_FRESH_DATABASE_URL"
BASE_REVISION = "f8a1b2c3d4e5"
TARGET_REVISION = "9c7d5e1f2a3b"


def _test_database_url(environment_name: str = TEST_DATABASE_URL_ENV) -> str:
    database_url = os.getenv(environment_name)
    if not database_url:
        pytest.skip(f"Set {environment_name} to a disposable local PostgreSQL database.")

    parsed = urlsplit(database_url)
    database_name = parsed.path.lstrip("/")
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("WhatsApp migration integration tests only allow loopback PostgreSQL hosts.")
    if not database_name.startswith("test_whatsapp_migration_"):
        pytest.fail("Test database name must start with 'test_whatsapp_migration_'.")
    return database_url


def _run_alembic(database_url: str, *arguments: str, expected_success: bool = True) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    environment["PYTHON_DOTENV_DISABLED"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if expected_success and result.returncode != 0:
        pytest.fail(f"Alembic command failed:\n{result.stdout}\n{result.stderr}")
    if not expected_success and result.returncode == 0:
        pytest.fail("Alembic downgrade unexpectedly succeeded.")
    return result


def test_existing_whatsapp_schema_is_adopted_without_data_loss():
    database_url = _test_database_url()
    _run_alembic(database_url, "upgrade", BASE_REVISION)

    from app.models.whatsapp import (
        WhatsAppConsent,
        WhatsAppMessage,
        WhatsAppNotificationSettings,
        WhatsAppOutbox,
        WhatsAppWebhookEvent,
    )

    sync_url = make_url(database_url).set(drivername="postgresql+psycopg2")
    engine = sa.create_engine(sync_url)
    tables = (
        WhatsAppConsent.__table__,
        WhatsAppNotificationSettings.__table__,
        WhatsAppMessage.__table__,
        WhatsAppOutbox.__table__,
        WhatsAppWebhookEvent.__table__,
    )

    with engine.begin() as connection:
        existing_names = set(sa.inspect(connection).get_table_names(schema="public"))
        if any(table.name in existing_names for table in tables):
            pytest.fail("Use a fresh disposable test database; WhatsApp tables already exist.")
        for table in tables:
            table.create(connection)

        user_id = connection.execute(
            sa.text(
                "INSERT INTO public.users "
                "(email, hashed_password, full_name, role, is_active, is_verified, created_at, updated_at) "
                "VALUES (:email, 'test-hash', 'Migration Test', 'CANDIDATE', true, true, now(), now()) "
                "RETURNING id"
            ),
            {"email": "whatsapp-migration-test@example.invalid"},
        ).scalar_one()
        connection.execute(
            sa.text(
                "INSERT INTO public.whatsapp_consents "
                "(user_id, phone_number, is_opted_in, consent_source, consent_timestamp, created_at, updated_at) "
                "VALUES (:user_id, '+15555550123', true, 'test', now(), now(), now())"
            ),
            {"user_id": user_id},
        )
        connection.execute(
            sa.text(
                "INSERT INTO public.whatsapp_notification_settings "
                "(user_id, application_confirmation_enabled, application_status_updates_enabled, "
                "marketing_messages_enabled, created_at, updated_at) "
                "VALUES (:user_id, true, true, false, now(), now())"
            ),
            {"user_id": user_id},
        )

        # Reproduce the schema created by the previous ORM model metadata.
        for table_name, columns in {
            "whatsapp_consents": ("is_opted_in", "created_at", "updated_at"),
            "whatsapp_notification_settings": (
                "application_confirmation_enabled",
                "application_status_updates_enabled",
                "marketing_messages_enabled",
                "created_at",
                "updated_at",
            ),
            "whatsapp_messages": ("delivery_status", "created_at", "updated_at"),
            "whatsapp_notification_outbox": (
                "status",
                "attempts",
                "max_attempts",
                "next_attempt_at",
                "created_at",
                "updated_at",
            ),
            "whatsapp_webhook_events": ("received_at", "processing_status"),
        }.items():
            for column_name in columns:
                connection.execute(
                    sa.text(
                        f"ALTER TABLE public.{table_name} "
                        f"ALTER COLUMN {column_name} DROP DEFAULT"
                    )
                )
        connection.execute(
            sa.text(
                "DROP INDEX public.ix_whatsapp_notification_outbox_status_next"
            )
        )
        connection.execute(
            sa.text(
                "ALTER TABLE public.whatsapp_consents "
                "ALTER COLUMN phone_number TYPE varchar(31)"
            )
        )

    mismatch = _run_alembic(
        database_url,
        "upgrade",
        "head",
        expected_success=False,
    )
    assert "Unexpected type for public.whatsapp_consents.phone_number" in (
        mismatch.stdout + mismatch.stderr
    )

    with engine.begin() as connection:
        assert connection.execute(
            sa.text("SELECT version_num FROM public.alembic_version")
        ).scalar_one() == BASE_REVISION
        assert connection.execute(
            sa.text("SELECT phone_number FROM public.whatsapp_consents")
        ).scalar_one() == "+15555550123"
        connection.execute(
            sa.text(
                "ALTER TABLE public.whatsapp_consents "
                "ALTER COLUMN phone_number TYPE varchar(32)"
            )
        )
        connection.execute(
            sa.text("CREATE SEQUENCE public.test_wrong_whatsapp_id_seq")
        )
        connection.execute(
            sa.text(
                "ALTER TABLE public.whatsapp_consents "
                "ALTER COLUMN id SET DEFAULT "
                "nextval('public.test_wrong_whatsapp_id_seq'::regclass)"
            )
        )

    sequence_mismatch = _run_alembic(
        database_url,
        "upgrade",
        "head",
        expected_success=False,
    )
    assert "id default does not reference its owned sequence" in (
        sequence_mismatch.stdout + sequence_mismatch.stderr
    )

    with engine.begin() as connection:
        assert connection.execute(
            sa.text("SELECT version_num FROM public.alembic_version")
        ).scalar_one() == BASE_REVISION
        connection.execute(
            sa.text(
                "ALTER TABLE public.whatsapp_consents "
                "ALTER COLUMN id SET DEFAULT "
                "nextval('public.whatsapp_consents_id_seq'::regclass)"
            )
        )
        connection.execute(
            sa.text("DROP SEQUENCE public.test_wrong_whatsapp_id_seq")
        )
        connection.execute(
            sa.text(
                "DROP INDEX public.ix_whatsapp_messages_meta_message_id"
            )
        )
        connection.execute(
            sa.text(
                "CREATE UNIQUE INDEX ix_whatsapp_messages_meta_message_id "
                "ON public.whatsapp_messages USING btree "
                "(meta_message_id varchar_pattern_ops)"
            )
        )

    operator_class_mismatch = _run_alembic(
        database_url,
        "upgrade",
        "head",
        expected_success=False,
    )
    assert "Unexpected PostgreSQL index semantics" in (
        operator_class_mismatch.stdout + operator_class_mismatch.stderr
    )

    with engine.begin() as connection:
        assert connection.execute(
            sa.text("SELECT version_num FROM public.alembic_version")
        ).scalar_one() == BASE_REVISION
        connection.execute(
            sa.text(
                "DROP INDEX public.ix_whatsapp_messages_meta_message_id"
            )
        )
        connection.execute(
            sa.text(
                "CREATE UNIQUE INDEX ix_whatsapp_messages_meta_message_id "
                "ON public.whatsapp_messages USING btree (meta_message_id)"
            )
        )
        connection.execute(
            sa.text(
                "CREATE UNIQUE INDEX test_conflicting_whatsapp_status "
                "ON public.whatsapp_messages (delivery_status)"
            )
        )

    index_conflict = _run_alembic(
        database_url,
        "upgrade",
        "head",
        expected_success=False,
    )
    assert "Unexpected index public.test_conflicting_whatsapp_status" in (
        index_conflict.stdout + index_conflict.stderr
    )

    with engine.begin() as connection:
        assert connection.execute(
            sa.text("SELECT version_num FROM public.alembic_version")
        ).scalar_one() == BASE_REVISION
        assert connection.execute(
            sa.text(
                "SELECT column_default FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = 'whatsapp_consents' "
                "AND column_name = 'created_at'"
            )
        ).scalar_one() is None
        assert "ix_whatsapp_notification_outbox_status_next" not in {
            index["name"]
            for index in sa.inspect(connection).get_indexes(
                "whatsapp_notification_outbox",
                schema="public",
            )
        }
        connection.execute(
            sa.text("DROP INDEX public.test_conflicting_whatsapp_status")
        )

    _run_alembic(database_url, "upgrade", "head")
    _run_alembic(database_url, "upgrade", "head")

    inspector = sa.inspect(engine)
    outbox_indexes = {
        index["name"]: index
        for index in inspector.get_indexes(
            "whatsapp_notification_outbox",
            schema="public",
        )
    }
    assert outbox_indexes["ix_whatsapp_notification_outbox_status_next"]["column_names"] == [
        "status",
        "next_attempt_at",
    ]

    with engine.begin() as connection:
        preserved_consent = connection.execute(
            sa.text(
                "SELECT user_id, phone_number, is_opted_in "
                "FROM public.whatsapp_consents"
            )
        ).one()
        preserved_settings = connection.execute(
            sa.text(
                "SELECT user_id, application_confirmation_enabled, "
                "application_status_updates_enabled, marketing_messages_enabled "
                "FROM public.whatsapp_notification_settings"
            )
        ).one()
        assert preserved_consent.phone_number == "+15555550123"
        assert preserved_consent.is_opted_in is True
        assert preserved_settings.application_confirmation_enabled is True
        assert preserved_settings.application_status_updates_enabled is True
        assert preserved_settings.marketing_messages_enabled is False

        defaults = {
            (column["name"], column["default"])
            for column in inspector.get_columns("whatsapp_notification_outbox", schema="public")
        }
        assert ("status", "'queued'::character varying") in defaults
        assert ("attempts", "0") in defaults

        with pytest.raises(IntegrityError):
            with connection.begin_nested():
                connection.execute(
                    sa.text(
                        "INSERT INTO public.whatsapp_consents "
                        "(user_id, phone_number) "
                        "VALUES (:user_id, '+15555550124')"
                    ),
                    {"user_id": preserved_consent.user_id},
                )

        outbox_id = connection.execute(
            sa.text(
                "INSERT INTO public.whatsapp_notification_outbox "
                "(user_id, event_type, recipient_phone, payload, idempotency_key) "
                "VALUES (:user_id, 'TEST', '+15555550123', "
                "'{\"job\": \"engineer\"}'::json, 'reconcile-test-key') "
                "RETURNING id"
            ),
            {"user_id": preserved_consent.user_id},
        ).scalar_one()
        assert connection.execute(
            sa.text(
                "SELECT payload FROM public.whatsapp_notification_outbox WHERE id = :id"
            ),
            {"id": outbox_id},
        ).scalar_one() == {"job": "engineer"}

        with pytest.raises(IntegrityError):
            with connection.begin_nested():
                connection.execute(
                    sa.text(
                        "INSERT INTO public.whatsapp_notification_outbox "
                        "(user_id, event_type, recipient_phone, payload, idempotency_key) "
                        "VALUES (:user_id, 'TEST', '+15555550123', "
                        "'{\"job\": \"duplicate\"}'::json, 'reconcile-test-key')"
                    ),
                    {"user_id": preserved_consent.user_id},
                )

        event_id = connection.execute(
            sa.text(
                "INSERT INTO public.whatsapp_webhook_events "
                "(event_identifier, event_type, payload) "
                "VALUES ('reconcile-test-event', 'TEST', '{\"ok\": true}'::json) "
                "RETURNING id"
            )
        ).scalar_one()
        assert connection.execute(
            sa.text(
                "SELECT payload FROM public.whatsapp_webhook_events WHERE id = :id"
            ),
            {"id": event_id},
        ).scalar_one() == {"ok": True}

        with pytest.raises(IntegrityError):
            with connection.begin_nested():
                connection.execute(
                    sa.text(
                        "INSERT INTO public.whatsapp_webhook_events "
                        "(event_identifier, event_type, payload) "
                        "VALUES ('reconcile-test-event', 'TEST', '{\"ok\": false}'::json)"
                    )
                )

        revision = connection.execute(
            sa.text("SELECT version_num FROM public.alembic_version")
        ).scalar_one()
        assert revision == TARGET_REVISION

    _run_alembic(
        database_url,
        "downgrade",
        BASE_REVISION,
        expected_success=False,
    )
    with engine.connect() as connection:
        revision = connection.execute(
            sa.text("SELECT version_num FROM public.alembic_version")
        ).scalar_one()
        assert revision == TARGET_REVISION
        assert connection.execute(
            sa.text("SELECT count(*) FROM public.whatsapp_consents")
        ).scalar_one() == 1
        assert connection.execute(
            sa.text("SELECT count(*) FROM public.whatsapp_notification_settings")
        ).scalar_one() == 1

    engine.dispose()


def test_missing_whatsapp_tables_are_created_on_fresh_database():
    database_url = _test_database_url(FRESH_DATABASE_URL_ENV)
    _run_alembic(database_url, "upgrade", "head")
    _run_alembic(database_url, "upgrade", "head")

    sync_url = make_url(database_url).set(drivername="postgresql+psycopg2")
    engine = sa.create_engine(sync_url)
    inspector = sa.inspect(engine)
    existing_tables = set(inspector.get_table_names(schema="public"))
    assert {
        "whatsapp_consents",
        "whatsapp_messages",
        "whatsapp_notification_outbox",
        "whatsapp_notification_settings",
        "whatsapp_webhook_events",
    }.issubset(existing_tables)

    outbox_indexes = {
        index["name"]: index
        for index in inspector.get_indexes(
            "whatsapp_notification_outbox",
            schema="public",
        )
    }
    assert outbox_indexes["ix_whatsapp_notification_outbox_status_next"]["column_names"] == [
        "status",
        "next_attempt_at",
    ]
    assert inspector.get_columns("whatsapp_notification_outbox", schema="public")[
        5
    ]["type"].__class__.__name__ == "JSON"
    engine.dispose()
