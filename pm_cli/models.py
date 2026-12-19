"""Domain models.

Relationships:
    User 1 ---- * Project      (a user owns many projects)
    Project 1 -- * Task        (a project has many tasks)
    Task * ---- * User         (a task can have many contributors, and a
                                user can contribute to many tasks)
"""

from datetime import date

from .errors import DuplicateError, NotFoundError, ValidationError
from .utils import clean_email, clean_text, key, timestamp


class Entity:
    """Base class: every model has a creation time and can describe itself."""

    def __init__(self, created_at=None):
        self._created_at = created_at or timestamp()

    @property
    def created_at(self):
        return self._created_at

    def to_dict(self):
        raise NotImplementedError("Subclasses must implement to_dict().")


class User(Entity):
    def __init__(self, name, email=None, created_at=None):
        super().__init__(created_at)
        self._name = clean_text(name, "User name")
        self._email = clean_email(email)
        self._projects = []

    @property
    def name(self):
        return self._name

    @property
    def email(self):
        return self._email

    @property
    def projects(self):
        # A copy, so outside code cannot change the list by accident
        return list(self._projects)

    def add_project(self, project):
        if project not in self._projects:
            self._projects.append(project)

    def to_dict(self):
        return {"name": self._name, "email": self._email, "created_at": self._created_at}

    def __repr__(self):
        return f"User({self._name!r})"


class Task(Entity):
    def __init__(self, title, due=None, done=False, completed_at=None, created_at=None):
        super().__init__(created_at)
        self.title = title
        self._due = due
        self._done = bool(done)
        self._completed_at = completed_at
        self._contributors = []

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = clean_text(value, "Task title")

    @property
    def due(self):
        return self._due

    @due.setter
    def due(self, value):
        self._due = value

    @property
    def done(self):
        return self._done

    @property
    def completed_at(self):
        return self._completed_at

    @property
    def contributors(self):
        return list(self._contributors)

    def assign(self, user):
        if user in self._contributors:
            raise DuplicateError(f"{user.name} is already assigned to '{self._title}'.")
        self._contributors.append(user)

    def complete(self):
        if self._done:
            raise ValidationError(f"Task '{self._title}' is already complete.")
        self._done = True
        self._completed_at = timestamp()

    def is_overdue(self, today=None):
        """A task is overdue when it has a due date in the past and is not done."""
        today = today or date.today()
        return bool(self._due) and not self._done and self._due < today

    def to_dict(self):
        return {
            "title": self._title,
            "done": self._done,
            "due": self._due.isoformat() if self._due else None,
            "completed_at": self._completed_at,
            "created_at": self._created_at,
            "contributors": [user.name for user in self._contributors],
        }

    def __repr__(self):
        return f"Task({self._title!r}, done={self._done})"


class Project(Entity):
    def __init__(self, title, owner, description="", created_at=None):
        super().__init__(created_at)
        self.title = title
        self.description = description
        self._owner = owner
        self._tasks = []
        owner.add_project(self)  # keep the User -> Projects link in sync

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = clean_text(value, "Project title")

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        value = " ".join((value or "").split())
        if len(value) > 300:
            raise ValidationError("Description must be 300 characters or fewer.")
        self._description = value

    @property
    def owner(self):
        return self._owner

    @property
    def tasks(self):
        return list(self._tasks)

    def add_task(self, task):
        if any(key(existing.title) == key(task.title) for existing in self._tasks):
            raise DuplicateError(
                f"Project '{self._title}' already has a task called '{task.title}'."
            )
        self._tasks.append(task)

    def get_task(self, title):
        for task in self._tasks:
            if key(task.title) == key(title):
                return task
        raise NotFoundError(f"Task '{title}' not found in project '{self._title}'.")

    @property
    def progress(self):
        """(completed tasks, total tasks)."""
        done = sum(1 for task in self._tasks if task.done)
        return done, len(self._tasks)

    @property
    def percent_complete(self):
        done, total = self.progress
        return round(done / total * 100) if total else 0

    @property
    def contributors(self):
        """Everyone assigned to at least one task, without duplicates."""
        people = {}
        for task in self._tasks:
            for user in task.contributors:
                people[key(user.name)] = user
        return sorted(people.values(), key=lambda user: key(user.name))

    def matches(self, term):
        """True if the term appears in the title, description, owner, or a task."""
        needle = key(term)
        haystacks = [self._title, self._description, self._owner.name]
        haystacks += [task.title for task in self._tasks]
        return any(needle in key(text) for text in haystacks)

    def to_dict(self):
        return {
            "title": self._title,
            "owner": self._owner.name,
            "description": self._description,
            "created_at": self._created_at,
            "tasks": [task.to_dict() for task in self._tasks],
        }

    def __repr__(self):
        return f"Project({self._title!r}, owner={self._owner.name!r})"
