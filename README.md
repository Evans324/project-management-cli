# Project Management CLI

A command-line tool for managing **users, projects, and tasks**. Data is saved
to a local JSON file, so everything you add is still there next time you run it.

![Tests and demo](screenshot.png)

## Features

- Create and list users
- Add projects to users and list or search them
- Add tasks to projects, assign contributors, set due dates, and mark them complete
- Edit project and task details
- Progress tracking per project and overdue detection for tasks
- Friendly error messages (no tracebacks) and clear `--help` for every command
- Data saved to JSON with safe, atomic writes

## Data model

```
User 1 ──── * Project      a user owns many projects (one-to-many)
Project 1 ── * Task        a project has many tasks (one-to-many)
Task * ──── * User         a task can have many contributors, and a user
                           can contribute to many tasks (many-to-many)
```

## Project structure

```
main.py              entry point
pm_cli/
  cli.py             argparse subcommands and command handlers
  display.py         terminal output (rich tables and colours)
  tracker.py         business logic: users, projects, tasks, saving
  models.py          Entity, User, Project, Task classes
  storage.py         JSON load/save with error handling
  utils.py           validation and date helpers
  errors.py          custom exceptions
tests/               pytest suite
data/data.json       sample data
```

The CLI layer never touches files or models directly. It calls `ProjectTracker`,
which uses `JsonStorage`, which keeps each concern separate and easy to test.

## Setup

Requires Python 3.10+.

```bash
git clone https://github.com/Evans324/project-management-cli.git
cd project-management-cli
pipenv install --dev
pipenv shell
```

Without pipenv:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Packages used: **rich** (tables and colour), **python-dateutil** (flexible date
parsing), **pytest** (testing).

## Usage

```bash
python main.py --help
python main.py <command> --help
```

| Command | Purpose |
|---|---|
| `add-user --name NAME [--email EMAIL]` | Create a user |
| `list-users` | List users |
| `add-project --user USER --title TITLE [--description TEXT]` | Add a project to a user |
| `list-projects [--user USER]` | List projects, optionally for one user |
| `search-projects --query TEXT` | Search titles, descriptions, owners, and task titles |
| `show-project --project TITLE` | Show a project with its tasks |
| `edit-project --project TITLE [--new-title T] [--description D]` | Edit a project |
| `add-task --project TITLE --title TITLE [--due DATE] [--assign USER ...]` | Add a task |
| `assign-task --project TITLE --task TITLE --user USER` | Add a contributor |
| `complete-task --project TITLE --task TITLE` | Mark a task complete |
| `edit-task --project TITLE --task TITLE [--new-title T] [--due DATE]` | Edit a task |

Example session:

```bash
python main.py add-user --name "Alex" --email alex@example.com
python main.py add-project --user "Alex" --title "CLI Tool"
python main.py add-task --project "CLI Tool" --title "Implement add-task" --due 2026-12-31 --assign Alex
python main.py complete-task --project "CLI Tool" --task "Implement add-task"
python main.py list-projects --user "Alex"
python main.py show-project --project "CLI Tool"
```

Names and titles are matched ignoring upper/lower case. Dates accept formats such
as `2026-12-31` or `31 Dec 2026`.

### Options

| Option | Meaning |
|---|---|
| `--data-file PATH` | Use a different JSON file (place it before the command) |
| `-v`, `--verbose` | Show debug logging |

You can also set the `PM_DATA_FILE` environment variable. To start fresh, delete
`data/data.json`.

## Running the tests

```bash
pytest
```

The tests cover validation, the models and their relationships, JSON storage
(including corrupt files), the tracker's business logic, saving and reloading,
and the CLI commands. Tests use temporary files, so your real data is never touched.

## Author

Evans Mitei
