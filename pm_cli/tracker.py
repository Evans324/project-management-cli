"""Business logic: manages users, projects, and tasks and keeps them saved.

This layer knows nothing about the command line, so it is easy to test and
could be reused by a different interface (for example a web app).
"""

import logging

from .errors import DuplicateError, NotFoundError, StorageError, ValidationError
from .models import Project, Task, User
from .utils import clean_text, key, parse_date

log = logging.getLogger(__name__)


class ProjectTracker:
    def __init__(self, storage):
        self._storage = storage
        self._users = {}
        self._projects = {}
        self._load()

    # ---------- loading and saving ----------

    def _load(self):
        data = self._storage.load()
        try:
            for item in data.get("users", []):
                user = User(item["name"], item.get("email"), item.get("created_at"))
                self._users[key(user.name)] = user

            for item in data.get("projects", []):
                owner = self.get_user(item["owner"])
                project = Project(
                    item["title"], owner, item.get("description", ""), item.get("created_at")
                )
                for raw in item.get("tasks", []):
                    task = Task(
                        raw["title"],
                        parse_date(raw.get("due")),
                        raw.get("done", False),
                        raw.get("completed_at"),
                        raw.get("created_at"),
                    )
                    for name in raw.get("contributors", []):
                        task.assign(self.get_user(name))
                    project.add_task(task)
                self._projects[key(project.title)] = project
        except (KeyError, TypeError, AttributeError) as exc:
            raise StorageError(f"The data file has an unexpected structure ({exc!r}).") from exc

        log.debug("Loaded %d users and %d projects", len(self._users), len(self._projects))

    def save(self):
        self._storage.save(
            {
                "users": [user.to_dict() for user in self._users.values()],
                "projects": [project.to_dict() for project in self._projects.values()],
            }
        )

    # ---------- users ----------

    def add_user(self, name, email=None):
        user = User(name, email)
        if key(user.name) in self._users:
            raise DuplicateError(f"User '{user.name}' already exists.")
        self._users[key(user.name)] = user
        self.save()
        log.debug("Added user %s", user.name)
        return user

    def get_user(self, name):
        try:
            return self._users[key(name)]
        except KeyError:
            raise NotFoundError(f"User '{name}' not found.") from None

    def list_users(self):
        return sorted(self._users.values(), key=lambda user: key(user.name))

    # ---------- projects ----------

    def add_project(self, user_name, title, description=""):
        owner = self.get_user(user_name)
        title = clean_text(title, "Project title")
        if key(title) in self._projects:
            raise DuplicateError(f"Project '{title}' already exists.")
        project = Project(title, owner, description)
        self._projects[key(project.title)] = project
        self.save()
        log.debug("Added project %s for %s", project.title, owner.name)
        return project

    def get_project(self, title):
        try:
            return self._projects[key(title)]
        except KeyError:
            raise NotFoundError(f"Project '{title}' not found.") from None

    def list_projects(self, user_name=None):
        projects = self.get_user(user_name).projects if user_name else self._projects.values()
        return sorted(projects, key=lambda project: key(project.title))

    def search_projects(self, term):
        term = clean_text(term, "Search term")
        found = [project for project in self._projects.values() if project.matches(term)]
        return sorted(found, key=lambda project: key(project.title))

    def edit_project(self, title, new_title=None, description=None):
        if new_title is None and description is None:
            raise ValidationError("Nothing to change. Use --new-title and/or --description.")
        project = self.get_project(title)

        if new_title is not None:
            new_title = clean_text(new_title, "Project title")
            if key(new_title) != key(project.title) and key(new_title) in self._projects:
                raise DuplicateError(f"Project '{new_title}' already exists.")
            del self._projects[key(project.title)]
            project.title = new_title
            self._projects[key(project.title)] = project

        if description is not None:
            project.description = description

        self.save()
        return project

    # ---------- tasks ----------

    def add_task(self, project_title, title, due=None, assignees=()):
        project = self.get_project(project_title)
        task = Task(title, parse_date(due))
        # Validate every assignee before touching the project, so a typo
        # never leaves a half-created task behind.
        for name in assignees:
            task.assign(self.get_user(name))
        project.add_task(task)
        self.save()
        log.debug("Added task %s to %s", task.title, project.title)
        return task

    def assign_task(self, project_title, task_title, user_name):
        task = self.get_project(project_title).get_task(task_title)
        task.assign(self.get_user(user_name))
        self.save()
        return task

    def complete_task(self, project_title, task_title):
        task = self.get_project(project_title).get_task(task_title)
        task.complete()
        self.save()
        return task

    def edit_task(self, project_title, task_title, new_title=None, due=None):
        if new_title is None and due is None:
            raise ValidationError("Nothing to change. Use --new-title and/or --due.")
        project = self.get_project(project_title)
        task = project.get_task(task_title)

        if new_title is not None:
            new_title = clean_text(new_title, "Task title")
            clash = any(
                key(other.title) == key(new_title) and other is not task
                for other in project.tasks
            )
            if clash:
                raise DuplicateError(f"Project '{project.title}' already has a task '{new_title}'.")
            task.title = new_title

        if due is not None:
            task.due = parse_date(due)

        self.save()
        return task
