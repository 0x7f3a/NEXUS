"""SQLite repositories and activity history."""

from __future__ import annotations

from nexus.core.models import Project
from nexus.storage.database import Database
from nexus.storage.repositories import ActivityRepository, ProjectRepository


def test_database_creates_schema(paths):
    database = Database(paths.database_file)
    with database.connect() as connection:
        tables = {
            row["name"]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    assert {"projects", "activity", "reports"} <= tables


def test_project_save_get_list_delete(paths, project):
    database = Database(paths.database_file)
    repo = ProjectRepository(database)
    repo.save(project)

    loaded = repo.get(project.id)
    assert loaded is not None
    assert loaded.name == project.name
    assert len(loaded.nodes) == 2

    summaries = repo.list_summaries()
    assert summaries[0].id == project.id
    assert summaries[0].nodes == 2
    assert repo.count() == 1
    assert repo.totals()["edges"] == 1

    repo.rename(project.id, "Renamed")
    assert repo.get(project.id).name == "Renamed"

    repo.delete(project.id)
    assert repo.get(project.id) is None
    assert repo.count() == 0


def test_activity_and_report_history(paths, project):
    database = Database(paths.database_file)
    activity = ActivityRepository(database)
    activity.log("project.save", f"Saved '{project.name}'", project.id)
    activity.log("analysis", "Analysed project", project.id)
    activity.record_report(project.id, "json", "/tmp/report.json")

    recent = activity.recent()
    assert recent[0]["kind"] == "analysis"
    assert len(recent) == 2
    reports = activity.reports()
    assert reports[0]["format"] == "json"
    assert reports[0]["path"] == "/tmp/report.json"


def test_reimport_same_id_updates_row(paths, project):
    database = Database(paths.database_file)
    repo = ProjectRepository(database)
    repo.save(project)
    project.name = "Updated name"
    project.touch()
    repo.save(project)
    assert repo.count() == 1
    assert repo.get(project.id).name == "Updated name"
