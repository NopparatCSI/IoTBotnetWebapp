"""Additive migrations for the Phase 1 preview."""

from .store import db, now


MIGRATIONS = {
    1: (
        """CREATE TABLE domain_events (
            id TEXT PRIMARY KEY, site TEXT NOT NULL, event_key TEXT NOT NULL UNIQUE,
            event_type TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT NOT NULL,
            entity_revision INTEGER NOT NULL, occurred_at TEXT NOT NULL,
            payload_version INTEGER NOT NULL, payload_json TEXT NOT NULL
        )""",
        """CREATE INDEX domain_event_source ON domain_events
            (event_type, site, entity_id, entity_revision DESC)""",
        """CREATE TABLE notification_outbox (
            event_id TEXT NOT NULL REFERENCES domain_events(id), recipient_id TEXT NOT NULL REFERENCES users(id),
            status TEXT NOT NULL CHECK(status IN ('pending','claimed','delivered','suppressed','dead')),
            attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at REAL NOT NULL,
            claim TEXT, lease_until REAL, last_error TEXT, completed_at TEXT,
            PRIMARY KEY(event_id,recipient_id)
        )""",
        "CREATE INDEX notification_outbox_work ON notification_outbox(status, next_attempt_at, lease_until)",
        """CREATE TABLE notification_delivery_attempts (
            claim TEXT PRIMARY KEY, event_id TEXT NOT NULL, recipient_id TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('claimed','delivered','suppressed','failed','lease_expired')),
            started_at TEXT NOT NULL, completed_at TEXT, error_code TEXT,
            FOREIGN KEY(event_id,recipient_id) REFERENCES notification_outbox(event_id,recipient_id)
        )""",
        """CREATE TABLE notifications (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE,
            site TEXT NOT NULL, recipient_id TEXT NOT NULL REFERENCES users(id),
            event_id TEXT NOT NULL REFERENCES domain_events(id),
            created_at TEXT NOT NULL, read_at TEXT, UNIQUE(recipient_id,event_id)
        )""",
        "CREATE INDEX notifications_inbox ON notifications(recipient_id,site,seq DESC)",
        """CREATE TABLE notification_read_receipts (
            site TEXT NOT NULL, actor_id TEXT NOT NULL REFERENCES users(id), request_key TEXT NOT NULL,
            request_sha TEXT NOT NULL, changed INTEGER NOT NULL,
            PRIMARY KEY(site,actor_id,request_key)
        )""",
    ),
    2: (
        """CREATE TABLE review_reminder_targets (
            task_id TEXT PRIMARY KEY REFERENCES tasks(id), revision INTEGER NOT NULL
        )""",
        """INSERT INTO review_reminder_targets SELECT id,revision FROM tasks
            WHERE assignee IS NOT NULL AND due_at IS NOT NULL""",
    ),
    3: (
        """CREATE TABLE cases (
            id TEXT PRIMARY KEY, site TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('open','in_progress','pending_evidence','resolved','closed')),
            priority TEXT NOT NULL CHECK(priority IN ('low','normal','high','urgent')),
            priority_reason TEXT NOT NULL, creator_id TEXT NOT NULL REFERENCES users(id),
            assignee_id TEXT REFERENCES users(id), due_at TEXT, revision INTEGER NOT NULL DEFAULT 0,
            resolution_summary TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, closed_at TEXT
        )""",
        "CREATE INDEX cases_site_updated ON cases(site,updated_at DESC,id DESC)",
        """CREATE TABLE case_members (
            case_id TEXT NOT NULL REFERENCES cases(id), user_id TEXT NOT NULL REFERENCES users(id),
            granted_by TEXT NOT NULL REFERENCES users(id), granted_at TEXT NOT NULL, revoked_at TEXT,
            PRIMARY KEY(case_id,user_id)
        )""",
        """CREATE TABLE case_tasks (
            id INTEGER PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id), task_id TEXT NOT NULL REFERENCES tasks(id),
            added_by TEXT NOT NULL REFERENCES users(id), added_at TEXT NOT NULL,
            removed_at TEXT, reason TEXT NOT NULL
        )""",
        "CREATE INDEX case_tasks_manifest ON case_tasks(case_id,task_id)",
        "CREATE UNIQUE INDEX case_tasks_one_current ON case_tasks(case_id,task_id) WHERE removed_at IS NULL",
        """CREATE TABLE active_case_tasks (
            task_id TEXT PRIMARY KEY REFERENCES tasks(id), case_id TEXT NOT NULL REFERENCES cases(id)
        )""",
        """CREATE TABLE case_events (
            id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id), revision INTEGER NOT NULL,
            event_type TEXT NOT NULL, actor_id TEXT NOT NULL REFERENCES users(id), payload TEXT NOT NULL,
            created_at TEXT NOT NULL, UNIQUE(case_id,revision)
        )""",
        """CREATE TABLE phase1_receipts (
            site TEXT NOT NULL, actor_id TEXT NOT NULL REFERENCES users(id), operation TEXT NOT NULL,
            request_key TEXT NOT NULL, request_hash TEXT NOT NULL, result_id TEXT NOT NULL,
            PRIMARY KEY(site,actor_id,operation,request_key)
        )""",
        """CREATE TABLE saved_views (
            id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES users(id), site TEXT NOT NULL,
            resource TEXT NOT NULL CHECK(resource IN ('analyses','reviews','cases')), name TEXT NOT NULL,
            schema_version INTEGER NOT NULL, definition TEXT NOT NULL, is_default INTEGER NOT NULL,
            revision INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            UNIQUE(owner_id,site,resource,name COLLATE NOCASE)
        )""",
        "CREATE UNIQUE INDEX saved_views_one_default ON saved_views(owner_id,site,resource) WHERE is_default=1",
    ),
    4: (
        """CREATE TABLE report_snapshots (
            id TEXT PRIMARY KEY, site TEXT NOT NULL, owner TEXT NOT NULL REFERENCES users(id),
            source_kind TEXT NOT NULL, source_id TEXT NOT NULL, source_revision INTEGER,
            payload TEXT NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL
        )""",
        """CREATE TABLE report_sources (
            snapshot_id TEXT NOT NULL REFERENCES report_snapshots(id),
            analysis_id TEXT NOT NULL REFERENCES analyses(id), PRIMARY KEY(snapshot_id,analysis_id)
        )""",
        """CREATE TABLE report_exports (
            id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES report_snapshots(id),
            format TEXT NOT NULL CHECK(format IN ('pdf','csv')), layout_version INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('queued','generating','ready','failed','cancelled')),
            attempt INTEGER NOT NULL DEFAULT 0, claim TEXT, lease_until REAL, error TEXT,
            created_at TEXT NOT NULL, expires_at TEXT NOT NULL
        )""",
        "CREATE INDEX report_export_work ON report_exports(status,created_at,lease_until)",
        """CREATE TABLE report_export_attempts (
            claim TEXT PRIMARY KEY, export_id TEXT NOT NULL REFERENCES report_exports(id),
            number INTEGER NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, error TEXT,
            UNIQUE(export_id,number)
        )""",
        """CREATE TABLE private_artifacts (
            export_id TEXT PRIMARY KEY REFERENCES report_exports(id), storage_key TEXT NOT NULL UNIQUE,
            sha256 TEXT NOT NULL, size INTEGER NOT NULL, media_type TEXT NOT NULL, created_at TEXT NOT NULL
        )""",
    ),
    5: (
        """CREATE TABLE event_projection_cursors (
            projector_key TEXT PRIMARY KEY, lower_bound TEXT NOT NULL
        )""",
        """INSERT INTO event_projection_cursors VALUES
            ('analysis.terminal',strftime('%Y-%m-%dT%H:%M:%f','now') || '+00:00')""",
    ),
    6: (
        """CREATE TABLE notification_preferences (
            site TEXT NOT NULL, user_id TEXT NOT NULL REFERENCES users(id), event_type TEXT NOT NULL,
            enabled INTEGER NOT NULL CHECK(enabled IN (0,1)), PRIMARY KEY(site,user_id,event_type)
        )""",
    ),
    7: (
        """ALTER TABLE report_snapshots ADD COLUMN case_csv_scope_version INTEGER NOT NULL DEFAULT 0
            CHECK(case_csv_scope_version IN (0,1))""",
    ),
}


def migrate():
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("""CREATE TABLE IF NOT EXISTS phase1_migrations (
            version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL
        )""")
        applied = {row["version"] for row in connection.execute("SELECT version FROM phase1_migrations")}
        for version, statements in sorted(MIGRATIONS.items()):
            if version in applied:
                continue
            for statement in statements:
                connection.execute(statement)
            connection.execute("INSERT INTO phase1_migrations VALUES (?,?)", (version, now()))
