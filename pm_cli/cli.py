"""Command-line interface built with argparse subcommands."""

import argparse
import logging

from . import display
from .errors import TrackerError
from .storage import JsonStorage
from .tracker import ProjectTracker

EXAMPLES = """examples:
  python main.py add-user --name "Alex" --email alex@example.com
  python main.py add-project --user "Alex" --title "CLI Tool"
  python main.py add-task --project "CLI Tool" --title "Implement add-task" --due 2026-12-31 --assign Alex
  python main.py complete-task --project "CLI Tool" --task "Implement add-task"
  python main.py list-projects --user "Alex"
  python main.py search-projects --query cli
"""


# ---------- command handlers: each receives the tracker and parsed arguments ----------

def cmd_add_user(tracker, args):
    user = tracker.add_user(args.name, args.email)
    display.success(f"User '{user.name}' created.")


def cmd_list_users(tracker, args):
    users = tracker.list_users()
    if users:
        display.show_users(users)
    else:
        display.info("No users yet. Add one with: add-user --name NAME")


def cmd_add_project(tracker, args):
    project = tracker.add_project(args.user, args.title, args.description)
    display.success(f"Project '{project.title}' added for {project.owner.name}.")


def cmd_list_projects(tracker, args):
    projects = tracker.list_projects(args.user)
    title = f"Projects for {args.user}" if args.user else "All projects"
    if projects:
        display.show_projects(projects, title)
    else:
        display.info("No projects found.")


def cmd_search_projects(tracker, args):
    projects = tracker.search_projects(args.query)
    if projects:
        display.show_projects(projects, f"Projects matching '{args.query}'")
    else:
        display.info(f"No projects match '{args.query}'.")


def cmd_show_project(tracker, args):
    display.show_project_detail(tracker.get_project(args.project))


def cmd_edit_project(tracker, args):
    project = tracker.edit_project(args.project, args.new_title, args.description)
    display.success(f"Project '{project.title}' updated.")


def cmd_add_task(tracker, args):
    task = tracker.add_task(args.project, args.title, args.due, args.assign)
    display.success(f"Task '{task.title}' added to '{args.project}'.")


def cmd_assign_task(tracker, args):
    task = tracker.assign_task(args.project, args.task, args.user)
    display.success(f"{args.user} assigned to '{task.title}'.")


def cmd_complete_task(tracker, args):
    task = tracker.complete_task(args.project, args.task)
    display.success(f"Task '{task.title}' marked as complete.")


def cmd_edit_task(tracker, args):
    task = tracker.edit_task(args.project, args.task, args.new_title, args.due)
    display.success(f"Task '{task.title}' updated.")


# ---------- parser ----------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="pm",
        description="Manage users, projects, and tasks from the command line.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--data-file", help="JSON file to use (default: data/data.json)")
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug logging")
    commands = parser.add_subparsers(dest="command", metavar="<command>")

    def command(name, handler, help_text):
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.set_defaults(func=handler)
        return sub

    sub = command("add-user", cmd_add_user, "Create a user")
    sub.add_argument("--name", required=True, help="the user's name")
    sub.add_argument("--email", help="optional email address")

    command("list-users", cmd_list_users, "List all users")

    sub = command("add-project", cmd_add_project, "Add a project to a user")
    sub.add_argument("--user", required=True, help="owner's name")
    sub.add_argument("--title", required=True, help="project title")
    sub.add_argument("--description", default="", help="short description")

    sub = command("list-projects", cmd_list_projects, "List projects, optionally for one user")
    sub.add_argument("--user", help="only show this user's projects")

    sub = command("search-projects", cmd_search_projects, "Search projects by text")
    sub.add_argument("--query", required=True, help="text to look for")

    sub = command("show-project", cmd_show_project, "Show a project and its tasks")
    sub.add_argument("--project", required=True, help="project title")

    sub = command("edit-project", cmd_edit_project, "Rename or re-describe a project")
    sub.add_argument("--project", required=True, help="current project title")
    sub.add_argument("--new-title", help="new title")
    sub.add_argument("--description", help="new description")

    sub = command("add-task", cmd_add_task, "Add a task to a project")
    sub.add_argument("--project", required=True, help="project title")
    sub.add_argument("--title", required=True, help="task title")
    sub.add_argument("--due", help="due date, e.g. 2026-12-31")
    sub.add_argument("--assign", nargs="+", default=[], metavar="USER", help="contributors")

    sub = command("assign-task", cmd_assign_task, "Add a contributor to a task")
    sub.add_argument("--project", required=True, help="project title")
    sub.add_argument("--task", required=True, help="task title")
    sub.add_argument("--user", required=True, help="user to assign")

    sub = command("complete-task", cmd_complete_task, "Mark a task as complete")
    sub.add_argument("--project", required=True, help="project title")
    sub.add_argument("--task", required=True, help="task title")

    sub = command("edit-task", cmd_edit_task, "Rename a task or change its due date")
    sub.add_argument("--project", required=True, help="project title")
    sub.add_argument("--task", required=True, help="current task title")
    sub.add_argument("--new-title", help="new title")
    sub.add_argument("--due", help="new due date")

    return parser


def main(argv=None):
    """Run the CLI. Returns 0 on success and 1 on an expected error."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s %(name)s: %(message)s")

    if not getattr(args, "func", None):
        parser.print_help()
        return 0

    try:
        tracker = ProjectTracker(JsonStorage(args.data_file))
        args.func(tracker, args)
    except TrackerError as exc:
        display.error(str(exc))
        return 1
    return 0
