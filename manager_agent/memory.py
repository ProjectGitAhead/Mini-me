from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from .config import MEMORY_DB_PATH


DEFAULT_USER = "default_user"


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class UserProfile:
    user_name: str = DEFAULT_USER
    thinking_style: str = ""
    workflow_preferences: str = ""
    operational_rules: str = ""
    updated_at: str = ""


class MemoryStore:
    """SQLite-backed memory for profile, preferences, rules, and interaction events."""

    def __init__(self, db_path: Path = MEMORY_DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._ensure_default_profile()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_profile (
                    user_name TEXT PRIMARY KEY,
                    thinking_style TEXT NOT NULL DEFAULT '',
                    workflow_preferences TEXT NOT NULL DEFAULT '',
                    operational_rules TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_name TEXT NOT NULL,
                    pref_key TEXT NOT NULL,
                    pref_value TEXT NOT NULL,
                    details TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_name, pref_key)
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    rule_text TEXT NOT NULL,
                    priority INTEGER NOT NULL DEFAULT 3,
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.commit()

    def _ensure_default_profile(self) -> None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT user_name FROM user_profile WHERE user_name = ?",
                (DEFAULT_USER,),
            ).fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO user_profile
                    (user_name, thinking_style, workflow_preferences, operational_rules, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (DEFAULT_USER, "", "", "", _now_utc_iso()),
                )
                conn.commit()

    def get_profile(self, user_name: str = DEFAULT_USER) -> UserProfile:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM user_profile WHERE user_name = ?",
                (user_name,),
            ).fetchone()
            if row is None:
                return UserProfile(user_name=user_name, updated_at=_now_utc_iso())

            return UserProfile(
                user_name=row["user_name"],
                thinking_style=row["thinking_style"],
                workflow_preferences=row["workflow_preferences"],
                operational_rules=row["operational_rules"],
                updated_at=row["updated_at"],
            )

    def update_profile(
        self,
        user_name: str = DEFAULT_USER,
        thinking_style: Optional[str] = None,
        workflow_preferences: Optional[str] = None,
        operational_rules: Optional[str] = None,
    ) -> UserProfile:
        existing = self.get_profile(user_name)
        updated = UserProfile(
            user_name=user_name,
            thinking_style=thinking_style if thinking_style is not None else existing.thinking_style,
            workflow_preferences=(
                workflow_preferences
                if workflow_preferences is not None
                else existing.workflow_preferences
            ),
            operational_rules=(
                operational_rules
                if operational_rules is not None
                else existing.operational_rules
            ),
            updated_at=_now_utc_iso(),
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_profile
                (user_name, thinking_style, workflow_preferences, operational_rules, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_name) DO UPDATE SET
                    thinking_style = excluded.thinking_style,
                    workflow_preferences = excluded.workflow_preferences,
                    operational_rules = excluded.operational_rules,
                    updated_at = excluded.updated_at
                """,
                (
                    updated.user_name,
                    updated.thinking_style,
                    updated.workflow_preferences,
                    updated.operational_rules,
                    updated.updated_at,
                ),
            )
            conn.commit()
        return updated

    def upsert_preference(
        self,
        key: str,
        value: str,
        details: Optional[str] = None,
        user_name: str = DEFAULT_USER,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO preferences (user_name, pref_key, pref_value, details, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_name, pref_key) DO UPDATE SET
                    pref_value = excluded.pref_value,
                    details = excluded.details,
                    updated_at = excluded.updated_at
                """,
                (user_name, key, value, details or "", _now_utc_iso()),
            )
            conn.commit()

    def add_workflow_rule(
        self,
        title: str,
        rule_text: str,
        priority: int = 3,
        user_name: str = DEFAULT_USER,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO workflow_rules (user_name, title, rule_text, priority, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_name, title, rule_text, priority, _now_utc_iso()),
            )
            conn.commit()

    def add_memory_entry(
        self, category: str, content: str, user_name: str = DEFAULT_USER
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO memory_entries (user_name, category, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user_name, category, content, _now_utc_iso()),
            )
            conn.commit()

    def list_memory_entries(
        self, limit: int = 20, user_name: str = DEFAULT_USER
    ) -> List[Dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, category, content, created_at
                FROM memory_entries
                WHERE user_name = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_name, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_profile_snapshot(self, user_name: str = DEFAULT_USER) -> Dict[str, object]:
        profile = self.get_profile(user_name=user_name)
        with self._connect() as conn:
            prefs = conn.execute(
                """
                SELECT pref_key, pref_value, details, updated_at
                FROM preferences
                WHERE user_name = ?
                ORDER BY pref_key
                """,
                (user_name,),
            ).fetchall()
            rules = conn.execute(
                """
                SELECT title, rule_text, priority, created_at
                FROM workflow_rules
                WHERE user_name = ?
                ORDER BY priority ASC, id DESC
                LIMIT 50
                """,
                (user_name,),
            ).fetchall()

        return {
            "profile": {
                "user_name": profile.user_name,
                "thinking_style": profile.thinking_style,
                "workflow_preferences": profile.workflow_preferences,
                "operational_rules": profile.operational_rules,
                "updated_at": profile.updated_at,
            },
            "preferences": [dict(row) for row in prefs],
            "workflow_rules": [dict(row) for row in rules],
            "recent_entries": self.list_memory_entries(limit=10, user_name=user_name),
        }
