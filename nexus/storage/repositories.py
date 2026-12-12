"""Repositories that map domain objects to SQLite rows."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from nexus.core.models import Project
from nexus.storage.database import Database


@dataclass(frozen=True)
class ProjectSummary:
    id: str
    name: str
    description: str
    created_at: str
    updated_at: str
    nodes: int
    edges: int

    @property
    def modified_display(self) -> str:
        try:
            stamp = datetime.fromisoformat(self.updated_at)
        except ValueError:
            return self.updated_at
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp.astimezone().strftime("%Y-%m-%d %H:%M")


class ProjectRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def save(self, project: Project) -> None:
        project.touch()
        payload = project.model_dump_json()
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO projects (id, name, description, created_at, updated_at, data)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    description = excluded.description,
                    updated_at = excluded.updated_at,
                    data = excluded.data
                """,
                (
                    project.id,
                    project.name.strip() or "Untitled project",
                    project.description,
                    project.created_at.isoformat(),
                    project.updated_at.isoformat(),
                    payload,
                ),
            )

    def get(self, project_id: str) -> Project | None:
        with self.database.connect() as connection:
            row = connection.execute("SELECT data FROM projects WHERE id = ?", (project_id,)).fetchone()
        if row is None:
            return None
        return Project.model_validate_json(row["data"])

    def list_summaries(self, limit: int = 100) -> list[ProjectSummary]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT id, name, description, created_at, updated_at, data FROM projects "
                "ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        summaries: list[ProjectSummary] = []
        for row in rows:
            try:
                project = Project.model_validate_json(row["data"])
                nodes, edges = len(project.nodes), len(project.edges)
            except Exception:
                nodes = edges = 0
            summaries.append(
                ProjectSummary(
                    id=row["id"],
                    name=row["name"],
                    description=row["description"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                    nodes=nodes,
                    edges=edges,
                )
            )
        return summaries

    def delete(self, project_id: str) -> None:
        with self.database.connect() as connection:
            connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def rename(self, project_id: str, name: str) -> None:
        project = self.get(project_id)
        if project is None:
            return
        project.name = name.strip() or project.name
        self.save(project)

    def count(self) -> int:
        with self.database.connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS total FROM projects").fetchone()
        return int(row["total"]) if row else 0

    def totals(self) -> dict[str, int]:
        totals = {"projects": 0, "nodes": 0, "edges": 0}
        with self.database.connect() as connection:
            rows = connection.execute("SELECT data FROM projects").fetchall()
        totals["projects"] = len(rows)
        for row in rows:
            try:
                project = Project.model_validate_json(row["data"])
            except Exception:
                continue
            totals["nodes"] += len(project.nodes)
            totals["edges"] += len(project.edges)
        return totals


class ActivityRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def log(self, kind: str, detail: str, project_id: str | None = None) -> None:
        with self.database.connect() as connection:
            connection.execute(
                "INSERT INTO activity (kind, detail, project_id, created_at) VALUES (?, ?, ?, ?)",
                (kind, detail, project_id, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )

    def recent(self, limit: int = 12) -> list[dict[str, str]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT kind, detail, created_at FROM activity ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def record_report(self, project_id: str, fmt: str, path: str) -> None:
        with self.database.connect() as connection:
            connection.execute(
                "INSERT INTO reports (project_id, format, path, created_at) VALUES (?, ?, ?, ?)",
                (project_id, fmt, path, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )

    def reports(self, limit: int = 20) -> list[dict[str, str]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT project_id, format, path, created_at FROM reports ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
