import json

import pytest

from pm_cli.errors import DuplicateError, NotFoundError, StorageError, ValidationError
from pm_cli.storage import JsonStorage
from pm_cli.tracker import ProjectTracker


def reload(data_file):
    return ProjectTracker(JsonStorage(data_file))


def test_add_user_and_duplicates(tracker):
    tracker.add_user("Alex", "alex@example.com")
    with pytest.raises(DuplicateError):
        tracker.add_user("  alex ")
    assert [user.name for user in tracker.list_users()] == ["Alex"]


def test_unknown_user_and_project_raise_not_found(tracker):
    with pytest.raises(NotFoundError):
        tracker.get_user("ghost")
    with pytest.raises(NotFoundError):
        tracker.get_project("ghost")


def test_add_project_links_to_owner(tracker):
    tracker.add_user("Alex")
    project = tracker.add_project("alex", "CLI Tool", "demo")
    assert tracker.get_user("Alex").projects == [project]
    with pytest.raises(DuplicateError):
        tracker.add_project("Alex", "cli tool")


def test_add_project_needs_existing_user(tracker):
    with pytest.raises(NotFoundError):
        tracker.add_project("Nobody", "P")


def test_list_projects_for_one_user(tracker):
    tracker.add_user("Alex")
    tracker.add_user("Sam")
    tracker.add_project("Alex", "Alpha")
    tracker.add_project("Sam", "Beta")
    assert [p.title for p in tracker.list_projects("Alex")] == ["Alpha"]
    assert [p.title for p in tracker.list_projects()] == ["Alpha", "Beta"]


def test_search_projects(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "CLI Tool")
    tracker.add_project("Alex", "Website")
    assert [p.title for p in tracker.search_projects("cli")] == ["CLI Tool"]
    assert tracker.search_projects("zzz") == []
    with pytest.raises(ValidationError):
        tracker.search_projects("  ")


def test_add_task_with_due_date_and_assignees(tracker):
    tracker.add_user("Alex")
    tracker.add_user("Sam")
    tracker.add_project("Alex", "P")
    task = tracker.add_task("P", "Build", "2026-12-31", ["Alex", "Sam"])
    assert task.due.isoformat() == "2026-12-31"
    assert [u.name for u in task.contributors] == ["Alex", "Sam"]


def test_add_task_with_unknown_assignee_leaves_no_task_behind(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "P")
    with pytest.raises(NotFoundError):
        tracker.add_task("P", "Build", assignees=["Ghost"])
    assert tracker.get_project("P").tasks == []


def test_add_task_rejects_bad_date_and_duplicates(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "P")
    with pytest.raises(ValidationError):
        tracker.add_task("P", "Build", "not a date")
    tracker.add_task("P", "Build")
    with pytest.raises(DuplicateError):
        tracker.add_task("P", "build")


def test_assign_and_complete_task(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "P")
    tracker.add_task("P", "Build")
    tracker.assign_task("P", "Build", "Alex")
    task = tracker.complete_task("P", "Build")
    assert task.done
    assert [u.name for u in task.contributors] == ["Alex"]


def test_edit_project_renames_and_updates_lookup(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "Old")
    tracker.edit_project("Old", new_title="New", description="fresh")
    assert tracker.get_project("new").description == "fresh"
    with pytest.raises(NotFoundError):
        tracker.get_project("Old")


def test_edit_project_validation(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "One")
    tracker.add_project("Alex", "Two")
    with pytest.raises(ValidationError):
        tracker.edit_project("One")
    with pytest.raises(DuplicateError):
        tracker.edit_project("One", new_title="two")


def test_edit_task_title_and_due(tracker):
    tracker.add_user("Alex")
    tracker.add_project("Alex", "P")
    tracker.add_task("P", "Build")
    tracker.add_task("P", "Test")
    task = tracker.edit_task("P", "Build", new_title="Build v2", due="2027-01-15")
    assert task.title == "Build v2" and task.due.isoformat() == "2027-01-15"
    with pytest.raises(DuplicateError):
        tracker.edit_task("P", "Test", new_title="build v2")
    with pytest.raises(ValidationError):
        tracker.edit_task("P", "Test")


def test_everything_survives_a_reload(tracker, data_file):
    tracker.add_user("Alex", "alex@example.com")
    tracker.add_user("Sam")
    tracker.add_project("Alex", "CLI Tool", "demo")
    tracker.add_task("CLI Tool", "Build", "2026-12-31", ["Alex", "Sam"])
    tracker.add_task("CLI Tool", "Test")
    tracker.complete_task("CLI Tool", "Build")

    again = reload(data_file)
    project = again.get_project("CLI Tool")
    assert again.get_user("Alex").email == "alex@example.com"
    assert again.get_user("Alex").projects == [project]
    assert project.progress == (1, 2)
    build = project.get_task("Build")
    assert build.done and build.due.isoformat() == "2026-12-31"
    assert [u.name for u in build.contributors] == ["Alex", "Sam"]


def test_unexpected_file_structure_is_reported(data_file):
    data_file.write_text(json.dumps({"users": [{"email": "no name key"}]}))
    with pytest.raises(StorageError):
        reload(data_file)
