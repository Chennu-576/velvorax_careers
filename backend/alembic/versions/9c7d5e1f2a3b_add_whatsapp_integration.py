"""Reconcile WhatsApp tables created by ORM setup utilities.

Revision ID: 9c7d5e1f2a3b
Revises: f8a1b2c3d4e5
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9c7d5e1f2a3b"
down_revision: Union[str, None] = "f8a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


SCHEMA = "public"
TABLE_NAMES = (
    "whatsapp_consents",
    "whatsapp_notification_settings",
    "whatsapp_messages",
    "whatsapp_notification_outbox",
    "whatsapp_webhook_events",
)

COLUMN_SPECS = {
    "whatsapp_consents": {
        "id": (sa.Integer(), False),
        "user_id": (sa.Integer(), False),
        "phone_number": (sa.String(32), False),
        "is_opted_in": (sa.Boolean(), False),
        "consent_source": (sa.String(50), True),
        "consent_timestamp": (sa.DateTime(timezone=True), True),
        "consent_revoked_at": (sa.DateTime(timezone=True), True),
        "created_at": (sa.DateTime(timezone=True), False),
        "updated_at": (sa.DateTime(timezone=True), False),
    },
    "whatsapp_notification_settings": {
        "id": (sa.Integer(), False),
        "user_id": (sa.Integer(), False),
        "application_confirmation_enabled": (sa.Boolean(), False),
        "application_status_updates_enabled": (sa.Boolean(), False),
        "marketing_messages_enabled": (sa.Boolean(), False),
        "created_at": (sa.DateTime(timezone=True), False),
        "updated_at": (sa.DateTime(timezone=True), False),
    },
    "whatsapp_messages": {
        "id": (sa.Integer(), False),
        "user_id": (sa.Integer(), False),
        "application_id": (sa.Integer(), True),
        "recipient_phone": (sa.String(32), False),
        "message_type": (sa.String(50), False),
        "template_name": (sa.String(100), False),
        "template_language": (sa.String(20), False),
        "message_content_snapshot": (sa.Text(), True),
        "meta_message_id": (sa.String(255), True),
        "delivery_status": (sa.String(30), False),
        "error_code": (sa.String(100), True),
        "error_message": (sa.Text(), True),
        "sent_at": (sa.DateTime(timezone=True), True),
        "delivered_at": (sa.DateTime(timezone=True), True),
        "read_at": (sa.DateTime(timezone=True), True),
        "failed_at": (sa.DateTime(timezone=True), True),
        "created_at": (sa.DateTime(timezone=True), False),
        "updated_at": (sa.DateTime(timezone=True), False),
    },
    "whatsapp_notification_outbox": {
        "id": (sa.Integer(), False),
        "user_id": (sa.Integer(), False),
        "application_id": (sa.Integer(), True),
        "event_type": (sa.String(50), False),
        "recipient_phone": (sa.String(32), False),
        "payload": (sa.JSON(), False),
        "idempotency_key": (sa.String(255), False),
        "status": (sa.String(30), False),
        "attempts": (sa.Integer(), False),
        "max_attempts": (sa.Integer(), False),
        "next_attempt_at": (sa.DateTime(timezone=True), False),
        "locked_at": (sa.DateTime(timezone=True), True),
        "last_error": (sa.Text(), True),
        "created_at": (sa.DateTime(timezone=True), False),
        "updated_at": (sa.DateTime(timezone=True), False),
    },
    "whatsapp_webhook_events": {
        "id": (sa.Integer(), False),
        "event_identifier": (sa.String(255), False),
        "event_type": (sa.String(100), False),
        "payload": (sa.JSON(), False),
        "received_at": (sa.DateTime(timezone=True), False),
        "processed_at": (sa.DateTime(timezone=True), True),
        "processing_status": (sa.String(30), False),
        "error_message": (sa.Text(), True),
    },
}

FOREIGN_KEYS = {
    "whatsapp_consents": (("user_id", "users", "id", "CASCADE"),),
    "whatsapp_notification_settings": (("user_id", "users", "id", "CASCADE"),),
    "whatsapp_messages": (
        ("user_id", "users", "id", "CASCADE"),
        ("application_id", "applications", "id", "SET NULL"),
    ),
    "whatsapp_notification_outbox": (
        ("user_id", "users", "id", "CASCADE"),
        ("application_id", "applications", "id", "CASCADE"),
    ),
    "whatsapp_webhook_events": (),
}

INDEX_SPECS = {
    "whatsapp_consents": (
        ("ix_whatsapp_consents_user_id", ("user_id",), True),
    ),
    "whatsapp_notification_settings": (
        ("ix_whatsapp_notification_settings_user_id", ("user_id",), True),
    ),
    "whatsapp_messages": (
        ("ix_whatsapp_messages_user_id", ("user_id",), False),
        ("ix_whatsapp_messages_application_id", ("application_id",), False),
        ("ix_whatsapp_messages_message_type", ("message_type",), False),
        ("ix_whatsapp_messages_delivery_status", ("delivery_status",), False),
        ("ix_whatsapp_messages_meta_message_id", ("meta_message_id",), True),
    ),
    "whatsapp_notification_outbox": (
        ("ix_whatsapp_notification_outbox_user_id", ("user_id",), False),
        ("ix_whatsapp_notification_outbox_application_id", ("application_id",), False),
        ("ix_whatsapp_notification_outbox_event_type", ("event_type",), False),
        ("ix_whatsapp_notification_outbox_idempotency_key", ("idempotency_key",), True),
        ("ix_whatsapp_notification_outbox_status", ("status",), False),
        ("ix_whatsapp_notification_outbox_next_attempt_at", ("next_attempt_at",), False),
        (
            "ix_whatsapp_notification_outbox_status_next",
            ("status", "next_attempt_at"),
            False,
        ),
    ),
    "whatsapp_webhook_events": (
        ("ix_whatsapp_webhook_events_event_identifier", ("event_identifier",), True),
    ),
}

SERVER_DEFAULTS = {
    "whatsapp_consents": {
        "is_opted_in": ("false", {"false"}),
        "created_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
        "updated_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
    },
    "whatsapp_notification_settings": {
        "application_confirmation_enabled": ("true", {"true"}),
        "application_status_updates_enabled": ("true", {"true"}),
        "marketing_messages_enabled": ("false", {"false"}),
        "created_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
        "updated_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
    },
    "whatsapp_messages": {
        "delivery_status": ("'queued'", {"queued"}),
        "created_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
        "updated_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
    },
    "whatsapp_notification_outbox": {
        "status": ("'queued'", {"queued"}),
        "attempts": ("0", {"0"}),
        "max_attempts": ("5", {"5"}),
        "next_attempt_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
        "created_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
        "updated_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
    },
    "whatsapp_webhook_events": {
        "received_at": ("now()", {"now()", "current_timestamp", "transaction_timestamp()"}),
        "processing_status": ("'received'", {"received"}),
    },
}


def _create_table(table_name: str) -> None:
    if table_name == "whatsapp_consents":
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("phone_number", sa.String(32), nullable=False),
            sa.Column("is_opted_in", sa.Boolean(), server_default=sa.text("false"), nullable=False),
            sa.Column("consent_source", sa.String(50), nullable=True),
            sa.Column("consent_timestamp", sa.DateTime(timezone=True), nullable=True),
            sa.Column("consent_revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], [f"{SCHEMA}.users.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
    elif table_name == "whatsapp_notification_settings":
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("application_confirmation_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
            sa.Column("application_status_updates_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
            sa.Column("marketing_messages_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], [f"{SCHEMA}.users.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
    elif table_name == "whatsapp_messages":
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("application_id", sa.Integer(), nullable=True),
            sa.Column("recipient_phone", sa.String(32), nullable=False),
            sa.Column("message_type", sa.String(50), nullable=False),
            sa.Column("template_name", sa.String(100), nullable=False),
            sa.Column("template_language", sa.String(20), nullable=False),
            sa.Column("message_content_snapshot", sa.Text(), nullable=True),
            sa.Column("meta_message_id", sa.String(255), nullable=True),
            sa.Column("delivery_status", sa.String(30), server_default=sa.text("'queued'"), nullable=False),
            sa.Column("error_code", sa.String(100), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["application_id"], [f"{SCHEMA}.applications.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["user_id"], [f"{SCHEMA}.users.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
    elif table_name == "whatsapp_notification_outbox":
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("application_id", sa.Integer(), nullable=True),
            sa.Column("event_type", sa.String(50), nullable=False),
            sa.Column("recipient_phone", sa.String(32), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column("idempotency_key", sa.String(255), nullable=False),
            sa.Column("status", sa.String(30), server_default=sa.text("'queued'"), nullable=False),
            sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
            sa.Column("max_attempts", sa.Integer(), server_default=sa.text("5"), nullable=False),
            sa.Column("next_attempt_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["application_id"], [f"{SCHEMA}.applications.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], [f"{SCHEMA}.users.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
    elif table_name == "whatsapp_webhook_events":
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_identifier", sa.String(255), nullable=False),
            sa.Column("event_type", sa.String(100), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("processing_status", sa.String(30), server_default=sa.text("'received'"), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=True),
            schema=SCHEMA,
        )
    else:
        raise RuntimeError(f"Unknown WhatsApp table in migration: {table_name}")


def _normalize_default(value: str) -> str:
    normalized = value.strip().lower()
    for cast in (
        "::character varying",
        "::varchar",
        "::text",
        "::boolean",
        "::integer",
        "::timestamp with time zone",
    ):
        normalized = normalized.replace(cast, "")
    while normalized.startswith("(") and normalized.endswith(")"):
        normalized = normalized[1:-1].strip()
    return normalized.strip().strip("'")


def _validate_columns(bind, table_name: str) -> None:
    inspector = sa.inspect(bind)
    actual_columns = {
        column["name"]: column
        for column in inspector.get_columns(table_name, schema=SCHEMA)
    }
    expected_columns = COLUMN_SPECS[table_name]
    missing = sorted(set(expected_columns) - set(actual_columns))
    extra = sorted(set(actual_columns) - set(expected_columns))
    if missing or extra:
        raise RuntimeError(
            f"Unexpected columns in {SCHEMA}.{table_name}: "
            f"missing={missing}, extra={extra}"
        )

    for column_name, (expected_type, expected_nullable) in expected_columns.items():
        actual = actual_columns[column_name]
        actual_type = actual["type"].compile(dialect=bind.dialect).lower()
        wanted_type = expected_type.compile(dialect=bind.dialect).lower()
        if actual_type != wanted_type:
            raise RuntimeError(
                f"Unexpected type for {SCHEMA}.{table_name}.{column_name}: "
                f"expected {wanted_type}, found {actual_type}"
            )
        if actual["nullable"] != expected_nullable:
            raise RuntimeError(
                f"Unexpected nullability for {SCHEMA}.{table_name}.{column_name}: "
                f"expected nullable={expected_nullable}, found nullable={actual['nullable']}"
            )

    id_default = actual_columns["id"].get("default") or ""
    if "nextval(" not in id_default.lower():
        raise RuntimeError(
            f"{SCHEMA}.{table_name}.id is not backed by a PostgreSQL sequence."
        )
    sequence_check = bind.execute(
        sa.text(
            "SELECT pg_get_serial_sequence(:table_name, 'id') AS owned_sequence, "
            "EXISTS ("
            "SELECT 1 "
            "FROM pg_attribute a "
            "JOIN pg_attrdef ad ON ad.adrelid = a.attrelid AND ad.adnum = a.attnum "
            "JOIN pg_depend dep "
            "ON dep.classid = 'pg_attrdef'::regclass AND dep.objid = ad.oid "
            "AND dep.refclassid = 'pg_class'::regclass "
            "JOIN pg_class seq ON seq.oid = dep.refobjid AND seq.relkind = 'S' "
            "WHERE a.attrelid = to_regclass(:table_name) "
            "AND a.attname = 'id' "
            "AND seq.oid = pg_get_serial_sequence(:table_name, 'id')::regclass"
            ") AS uses_owned_sequence"
        ),
        {"table_name": f"{SCHEMA}.{table_name}"},
    ).one()
    if sequence_check.owned_sequence is None:
        raise RuntimeError(f"Missing owned ID sequence for {SCHEMA}.{table_name}.id.")
    if not sequence_check.uses_owned_sequence:
        raise RuntimeError(
            f"{SCHEMA}.{table_name}.id default does not reference its owned sequence."
        )


def _ensure_primary_key(bind, table_name: str) -> None:
    primary_key = sa.inspect(bind).get_pk_constraint(table_name, schema=SCHEMA)
    columns = primary_key.get("constrained_columns") or []
    if columns != ["id"]:
        raise RuntimeError(
            f"Unexpected primary key for {SCHEMA}.{table_name}: expected ['id'], found {columns}."
        )


def _ensure_foreign_keys(table_name: str) -> None:
    inspector = sa.inspect(op.get_bind())
    existing = inspector.get_foreign_keys(table_name, schema=SCHEMA)
    for local_column, target_table, target_column, ondelete in FOREIGN_KEYS[table_name]:
        exact = [
            item for item in existing
            if item.get("constrained_columns") == [local_column]
            and item.get("referred_table") == target_table
            and item.get("referred_columns") == [target_column]
            and (item.get("options") or {}).get("ondelete", "").upper() == ondelete
        ]
        if exact:
            continue
        conflicting = [
            item for item in existing
            if item.get("constrained_columns") == [local_column]
        ]
        if conflicting:
            raise RuntimeError(
                f"Unexpected foreign key for {SCHEMA}.{table_name}.{local_column}; "
                f"expected {target_table}.{target_column} ON DELETE {ondelete}."
            )
        op.create_foreign_key(
            f"fk_{table_name}_{local_column}",
            table_name,
            target_table,
            [local_column],
            [target_column],
            source_schema=SCHEMA,
            referent_schema=SCHEMA,
            ondelete=ondelete,
        )

    refreshed = sa.inspect(op.get_bind()).get_foreign_keys(table_name, schema=SCHEMA)
    actual_keys = {
        (
            tuple(item.get("constrained_columns") or ()),
            item.get("referred_table"),
            tuple(item.get("referred_columns") or ()),
            (item.get("options") or {}).get("ondelete", "").upper(),
        )
        for item in refreshed
    }
    expected_keys = {
        ((local_column,), target_table, (target_column,), ondelete)
        for local_column, target_table, target_column, ondelete in FOREIGN_KEYS[table_name]
    }
    if actual_keys != expected_keys:
        raise RuntimeError(
            f"Unexpected foreign-key set for {SCHEMA}.{table_name}: "
            f"expected={sorted(expected_keys)}, found={sorted(actual_keys)}."
        )


def _ensure_defaults(bind, table_name: str) -> None:
    columns = {
        column["name"]: column
        for column in sa.inspect(bind).get_columns(table_name, schema=SCHEMA)
    }
    for column_name, (expression, accepted_values) in SERVER_DEFAULTS[table_name].items():
        current = columns[column_name].get("default")
        if current is None:
            op.alter_column(
                table_name,
                column_name,
                schema=SCHEMA,
                server_default=sa.text(expression),
            )
            continue
        normalized = _normalize_default(current)
        if normalized not in accepted_values:
            raise RuntimeError(
                f"Unexpected server default for {SCHEMA}.{table_name}.{column_name}: "
                f"{current!r}"
            )


def _validate_index_inventory(bind, table_name: str, require_all: bool) -> set:
    inspector = sa.inspect(bind)
    indexes = inspector.get_indexes(table_name, schema=SCHEMA)
    unique_constraints = inspector.get_unique_constraints(table_name, schema=SCHEMA)
    expected_signatures = {
        (tuple(columns), unique)
        for _, columns, unique in INDEX_SPECS[table_name]
    }
    primary_key = inspector.get_pk_constraint(table_name, schema=SCHEMA)
    primary_key_name = primary_key.get("name")
    seen_signatures = set()

    for index in indexes:
        if primary_key_name and index.get("duplicates_constraint") == primary_key_name:
            continue
        columns = index.get("column_names")
        signature = (tuple(columns or ()), bool(index.get("unique")))
        if signature not in expected_signatures:
            raise RuntimeError(
                f"Unexpected index {SCHEMA}.{index.get('name')} on "
                f"{SCHEMA}.{table_name}: columns={columns}, "
                f"unique={bool(index.get('unique'))}."
            )
        options = index.get("dialect_options") or {}
        if options.get("postgresql_where") is not None:
            raise RuntimeError(
                f"Partial index {SCHEMA}.{index.get('name')} is not accepted."
            )
        if index.get("include_columns"):
            raise RuntimeError(
                f"Index {SCHEMA}.{index.get('name')} has unexpected included columns."
            )
        access_method = options.get("postgresql_using")
        if access_method and access_method.lower() != "btree":
            raise RuntimeError(
                f"Index {SCHEMA}.{index.get('name')} must use btree."
            )
        index_semantics = bind.execute(
            sa.text(
                "SELECT i.indisvalid, i.indisready, i.indislive, "
                "am.amname, i.indpred IS NULL AS has_no_predicate, "
                "i.indexprs IS NULL AS has_no_expressions, "
                "i.indnkeyatts = i.indnatts AS has_no_included_columns, "
                "position('nulls not distinct' IN lower(pg_get_indexdef(idx.oid))) = 0 "
                "AS uses_default_null_uniqueness, "
                "bool_and(opc.opcdefault) AS uses_default_operator_classes, "
                "bool_and(i.indcollation[(key.ordinality - 1)::int] = a.attcollation) "
                "AS uses_default_collations, "
                "bool_and(i.indoption[(key.ordinality - 1)::int] = 0) "
                "AS uses_default_sorting "
                "FROM pg_class idx "
                "JOIN pg_namespace ns ON ns.oid = idx.relnamespace "
                "JOIN pg_index i ON i.indexrelid = idx.oid "
                "JOIN pg_am am ON am.oid = idx.relam "
                "CROSS JOIN LATERAL unnest(i.indkey) WITH ORDINALITY "
                "AS key(attnum, ordinality) "
                "JOIN pg_attribute a ON a.attrelid = i.indrelid "
                "AND a.attnum = key.attnum "
                "JOIN pg_opclass opc "
                "ON opc.oid = i.indclass[(key.ordinality - 1)::int] "
                "WHERE ns.nspname = :schema "
                "AND idx.relname = :index_name "
                "AND i.indrelid = to_regclass(:table_name) "
                "GROUP BY i.indisvalid, i.indisready, i.indislive, am.amname, "
                "i.indpred, i.indexprs, i.indnkeyatts, i.indnatts, idx.oid"
            ),
            {
                "schema": SCHEMA,
                "index_name": index.get("name"),
                "table_name": f"{SCHEMA}.{table_name}",
            },
        ).one_or_none()
        if index_semantics is None:
            raise RuntimeError(
                f"Unable to validate PostgreSQL index semantics for "
                f"{SCHEMA}.{index.get('name')}."
            )
        if not (
            index_semantics.indisvalid
            and index_semantics.indisready
            and index_semantics.indislive
            and index_semantics.amname == "btree"
            and index_semantics.has_no_predicate
            and index_semantics.has_no_expressions
            and index_semantics.has_no_included_columns
            and index_semantics.uses_default_null_uniqueness
            and index_semantics.uses_default_operator_classes
            and index_semantics.uses_default_collations
            and index_semantics.uses_default_sorting
        ):
            raise RuntimeError(
                f"Unexpected PostgreSQL index semantics for "
                f"{SCHEMA}.{index.get('name')}."
            )
        if signature in seen_signatures:
            raise RuntimeError(
                f"Duplicate equivalent index found on {SCHEMA}.{table_name}: {columns}."
            )
        seen_signatures.add(signature)

    expected_unique_columns = {
        tuple(columns)
        for _, columns, unique in INDEX_SPECS[table_name]
        if unique
    }
    for constraint in unique_constraints:
        columns = tuple(constraint.get("column_names") or ())
        if columns not in expected_unique_columns:
            raise RuntimeError(
                f"Unexpected unique constraint {SCHEMA}.{constraint.get('name')} "
                f"on {SCHEMA}.{table_name}: columns={columns}."
            )
        seen_signatures.add((columns, True))

    checks = inspector.get_check_constraints(table_name, schema=SCHEMA)
    if checks:
        names = sorted(check.get("name") or "<unnamed>" for check in checks)
        raise RuntimeError(
            f"Unexpected check constraints on {SCHEMA}.{table_name}: {names}."
        )

    extra_constraint_types = bind.execute(
        sa.text(
            "SELECT conname, contype "
            "FROM pg_constraint "
            "WHERE conrelid = to_regclass(:table_name) "
            "AND contype NOT IN ('p', 'f', 'u', 'n')"
        ),
        {"table_name": f"{SCHEMA}.{table_name}"},
    ).all()
    if extra_constraint_types:
        raise RuntimeError(
            f"Unexpected PostgreSQL constraints on {SCHEMA}.{table_name}: "
            f"{[(row.conname, row.contype) for row in extra_constraint_types]}."
        )

    if require_all and expected_signatures - seen_signatures:
        raise RuntimeError(
            f"Missing required indexes on {SCHEMA}.{table_name}: "
            f"{sorted(expected_signatures - seen_signatures)}."
        )
    return seen_signatures


def _ensure_indexes(bind, table_name: str) -> None:
    seen_signatures = _validate_index_inventory(bind, table_name, require_all=False)
    for name, columns, unique in INDEX_SPECS[table_name]:
        signature = (tuple(columns), unique)
        if signature in seen_signatures:
            continue
        op.create_index(
            name,
            table_name,
            list(columns),
            unique=unique,
            schema=SCHEMA,
        )
        seen_signatures.add(signature)
    _validate_index_inventory(bind, table_name, require_all=True)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names(schema=SCHEMA))

    for dependency in ("users", "applications"):
        if dependency not in existing_tables:
            raise RuntimeError(
                f"Required base table {SCHEMA}.{dependency} is missing; "
                "WhatsApp reconciliation was stopped without changing existing tables."
            )

    for table_name in TABLE_NAMES:
        if table_name not in existing_tables:
            _create_table(table_name)

    for table_name in TABLE_NAMES:
        _validate_columns(bind, table_name)
        _ensure_primary_key(bind, table_name)
        _ensure_foreign_keys(table_name)
        _ensure_defaults(bind, table_name)
        _ensure_indexes(bind, table_name)


def downgrade() -> None:
    raise RuntimeError(
        "WhatsApp reconciliation is intentionally irreversible: existing tables and "
        "data may predate this migration. Use a reviewed manual rollback plan."
    )
