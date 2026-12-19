from datetime import date

import pytest

from pm_cli.errors import DuplicateError, NotFoundError, ValidationError
from pm_cli.models import Project, Task, User


def test_user_validates_name_and_email():
    assert User("  Alex ", "a@b.co").name == "Alex"
    with pytest.raises(ValidationError):
        User("")
    with pytest.raises(ValidationError):
        User("Alex", "bad-email")


def test_project_registers_itself_with_its_owner():
    alex = User("Alex")
    project = Project("CLI Tool", alex)
    assert alex.projects == [project]
    assert project.owner is alex


def test_user_projects_returns_a_copy():
    alex = User("Alex")
    Project("CLI Tool", alex)
    alex.projects.clear()
    assert len(alex.projects) == 1


def test_project_rejects_duplicate_task_titles_ignoring_case():
    project = Project("P", User("Alex"))
    project.add_task(Task("Write code"))
    with pytest.raises(DuplicateError):
        project.add_task(Task("write CODE"))


def test_get_task_is_case_insensitive_and_raises_when_missing():
    project = Project("P", User("Alex"))
    task = Task("Write code")
    project.add_task(task)
    assert project.get_task("WRITE code") is task
    with pytest.raises(NotFoundError):
        project.get_task("nope")


def test_task_complete_and_double_complete():
    task = Task("A")
    task.complete()
    assert task.done and task.completed_at
    with pytest.raises(ValidationError):
        task.complete()


def test_task_assign_rejects_same_user_twice():
    task, alex = Task("A"), User("Alex")
    task.assign(alex)
    with pytest.raises(DuplicateError):
        task.assign(alex)


def test_task_overdue_logic():
    today = date(2026, 6, 1)
    assert Task("A", due=date(2026, 5, 1)).is_overdue(today) is True
    assert Task("A", due=date(2026, 7, 1)).is_overdue(today) is False
    assert Task("A").is_overdue(today) is False
    done = Task("A", due=date(2026, 5, 1))
    done.complete()
    assert done.is_overdue(today) is False


def test_project_progress_and_contributors():
    alex, sam = User("Alex"), User("Sam")
    project = Project("P", alex)
    first, second = Task("One"), Task("Two")
    first.assign(sam)
    second.assign(alex)
    second.assign(sam)
    project.add_task(first)
    project.add_task(second)
    first.complete()
    assert project.progress == (1, 2)
    assert project.percent_complete == 50
    assert [user.name for user in project.contributors] == ["Alex", "Sam"]


def test_empty_project_has_zero_percent():
    assert Project("P", User("Alex")).percent_complete == 0


def test_project_matches_searches_title_description_owner_and_tasks():
    project = Project("CLI Tool", User("Alex"), "Command line helper")
    project.add_task(Task("Write docs"))
    for term in ["cli", "helper", "alex", "DOCS"]:
        assert project.matches(term)
    assert not project.matches("zebra")


def test_description_length_limit():
    with pytest.raises(ValidationError):
        Project("P", User("Alex"), "x" * 301)


def test_to_dict_contains_relationships_by_name():
    alex = User("Alex")
    project = Project("P", alex)
    task = Task("T", due=date(2026, 12, 31))
    task.assign(alex)
    project.add_task(task)
    data = project.to_dict()
    assert data["owner"] == "Alex"
    assert data["tasks"][0]["due"] == "2026-12-31"
    assert data["tasks"][0]["contributors"] == ["Alex"]
