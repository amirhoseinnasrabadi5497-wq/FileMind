"""SQLite repositories for settings, activity logs, recent roots, and organization batches."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from filemind.constants import DEFAULT_SETTINGS
from filemind.database.db import Database
from filemind.models.file_models import (
    ActivityRecord,
    OrganizationBatchSummary,
    OrganizationItemResult,
)


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class SettingsRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def get_all(self) -> dict[str, Any]:
        merged: dict[str, Any] = dict(DEFAULT_SETTINGS)
        rows = self._db.fetchall("SELECT key, value_json FROM settings")
        for row in rows:
            try:
                merged[row["key"]] = json.loads(row["value_json"])
            except (TypeError, json.JSONDecodeError):
                continue
        return merged

    def get(self, key: str, default: Any = None) -> Any:
        row = self._db.fetchone("SELECT value_json FROM settings WHERE key = ?", (key,))
        if row is None:
            return DEFAULT_SETTINGS.get(key, default)
        try:
            return json.loads(row["value_json"])
        except (TypeError, json.JSONDecodeError):
            return DEFAULT_SETTINGS.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._db.execute(
            """
            INSERT INTO settings(key, value_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value_json = excluded.value_json,
                updated_at = excluded.updated_at
            """,
            (key, json.dumps(value), _now_iso()),
        )

    def set_many(self, values: dict[str, Any]) -> None:
        now = _now_iso()
        rows = [(k, json.dumps(v), now) for k, v in values.items()]
        self._db.executemany(
            """
            INSERT INTO settings(key, value_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value_json = excluded.value_json,
                updated_at = excluded.updated_at
            """,
            rows,
        )

    def reset_defaults(self) -> None:
        self._db.execute("DELETE FROM settings")
        self.set_many(dict(DEFAULT_SETTINGS))


class ActivityRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def log(
        self,
        action: str,
        status: str,
        summary: str,
        *,
        root_path: str = "",
        details: dict[str, Any] | None = None,
    ) -> int:
        payload = json.dumps(details or {}, ensure_ascii=False, indent=2)
        cur = self._db.execute(
            """
            INSERT INTO activity_logs(timestamp, action, status, root_path, summary, details_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (_now_iso(), action, status, root_path, summary, payload),
        )
        return int(cur.lastrowid or 0)

    def list_records(
        self,
        *,
        limit: int = 200,
        action_filter: str = "",
        status_filter: str = "",
        search_text: str = "",
    ) -> list[ActivityRecord]:
        clauses: list[str] = []
        params: list[Any] = []
        if action_filter and action_filter != "All":
            clauses.append("action = ?")
            params.append(action_filter)
        if status_filter and status_filter != "All":
            clauses.append("status = ?")
            params.append(status_filter)
        if search_text.strip():
            like = f"%{search_text.strip()}%"
            clauses.append("(summary LIKE ? OR root_path LIKE ? OR details_json LIKE ?)")
            params.extend([like, like, like])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        rows = self._db.fetchall(
            f"""
            SELECT id, timestamp, action, status, root_path, summary, details_json
            FROM activity_logs
            {where}
            ORDER BY id DESC
            LIMIT ?
            """,
            tuple(params),
        )
        return [
            ActivityRecord(
                id=int(r["id"]),
                timestamp=str(r["timestamp"]),
                action=str(r["action"]),
                status=str(r["status"]),
                root_path=str(r["root_path"]),
                summary=str(r["summary"]),
                details_json=str(r["details_json"]),
            )
            for r in rows
        ]

    def distinct_actions(self) -> list[str]:
        rows = self._db.fetchall("SELECT DISTINCT action FROM activity_logs ORDER BY action ASC")
        return [str(r["action"]) for r in rows]

    def count(self) -> int:
        row = self._db.fetchone("SELECT COUNT(*) AS cnt FROM activity_logs")
        return int(row["cnt"]) if row else 0

    def clear_all(self) -> int:
        before = self.count()
        self._db.execute("DELETE FROM activity_logs")
        return before

    def upsert_recent_root(self, path: str, total_files: int, total_size: int) -> None:
        self._db.execute(
            """
            INSERT INTO recent_roots(path, last_scanned_at, total_files, total_size)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                last_scanned_at = excluded.last_scanned_at,
                total_files = excluded.total_files,
                total_size = excluded.total_size
            """,
            (path, _now_iso(), total_files, total_size),
        )

    def get_recent_roots(self, limit: int = 5) -> list[dict[str, Any]]:
        rows = self._db.fetchall(
            """
            SELECT path, last_scanned_at, total_files, total_size
            FROM recent_roots
            ORDER BY last_scanned_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(r) for r in rows]


class OrganizationRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def create_batch(self, root_path: str, items: list[OrganizationItemResult]) -> int:
        moved_count = sum(1 for item in items if item.status == "moved")
        cur = self._db.execute(
            """
            INSERT INTO organization_batches(timestamp, root_path, moved_count, undone)
            VALUES (?, ?, ?, 0)
            """,
            (_now_iso(), root_path, moved_count),
        )
        batch_id = int(cur.lastrowid or 0)
        if items:
            self._db.executemany(
                """
                INSERT INTO organization_items(
                    batch_id, source_path, destination_path, category, status, error
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        batch_id,
                        item.source_path,
                        item.destination_path,
                        item.category,
                        item.status,
                        item.error,
                    )
                    for item in items
                ],
            )
        return batch_id

    def get_latest_undoable_batch(self, root_path: str = "") -> OrganizationBatchSummary | None:
        if root_path:
            row = self._db.fetchone(
                """
                SELECT id, timestamp, root_path, moved_count, undone
                FROM organization_batches
                WHERE undone = 0 AND moved_count > 0 AND lower(root_path) = lower(?)
                ORDER BY id DESC
                LIMIT 1
                """,
                (root_path,),
            )
        else:
            row = self._db.fetchone(
                """
                SELECT id, timestamp, root_path, moved_count, undone
                FROM organization_batches
                WHERE undone = 0 AND moved_count > 0
                ORDER BY id DESC
                LIMIT 1
                """
            )
        if not row:
            return None
        return OrganizationBatchSummary(
            batch_id=int(row["id"]),
            timestamp=str(row["timestamp"]),
            root_path=str(row["root_path"]),
            moved_count=int(row["moved_count"]),
            undone=bool(row["undone"]),
        )

    def get_moved_items(self, batch_id: int) -> list[OrganizationItemResult]:
        rows = self._db.fetchall(
            """
            SELECT source_path, destination_path, category, status, error
            FROM organization_items
            WHERE batch_id = ? AND status = 'moved'
            ORDER BY id DESC
            """,
            (batch_id,),
        )
        return [
            OrganizationItemResult(
                source_path=str(r["source_path"]),
                destination_path=str(r["destination_path"]),
                category=str(r["category"]),
                status=str(r["status"]),
                error=str(r["error"]),
            )
            for r in rows
        ]

    def mark_batch_undone(self, batch_id: int) -> None:
        self._db.execute("UPDATE organization_batches SET undone = 1 WHERE id = ?", (batch_id,))
        self._db.execute(
            "UPDATE organization_items SET status = 'undone' WHERE batch_id = ? AND status = 'moved'",
            (batch_id,),
        )
