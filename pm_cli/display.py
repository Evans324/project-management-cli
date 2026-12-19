"""All terminal output lives here, built with the `rich` package."""

from rich.console import Console
from rich.markup import escape
from rich.table import Table

from .utils import format_date

console = Console()
error_console = Console(stderr=True)


def _text(value):
    """Escape user text so characters like [ ] are never read as styling."""
    return escape(str(value))


def success(message):
    console.print(f"[green]✔[/green] {_text(message)}")


def info(message):
    console.print(f"[cyan]{_text(message)}[/cyan]")


def error(message):
    error_console.print(f"[bold red]Error:[/bold red] {_text(message)}")


def show_users(users):
    table = Table(title="Users")
    table.add_column("Name", style="bold")
    table.add_column("Email")
    table.add_column("Projects", justify="right")
    for user in users:
        table.add_row(_text(user.name), _text(user.email or "-"), str(len(user.projects)))
    console.print(table)


def show_projects(projects, title="Projects"):
    table = Table(title=_text(title))
    table.add_column("Project", style="bold")
    table.add_column("Owner")
    table.add_column("Tasks done", justify="right")
    table.add_column("Progress", justify="right")
    for project in projects:
        done, total = project.progress
        table.add_row(
            _text(project.title),
            _text(project.owner.name),
            f"{done}/{total}",
            f"{project.percent_complete}%",
        )
    console.print(table)


def show_project_detail(project):
    done, total = project.progress
    console.print(f"[bold]{_text(project.title)}[/bold]  (owner: {_text(project.owner.name)})")
    if project.description:
        console.print(_text(project.description))
    console.print(f"Progress: {done}/{total} tasks ({project.percent_complete}%)")

    if not project.tasks:
        info("No tasks yet.")
        return

    table = Table()
    table.add_column("Task", style="bold")
    table.add_column("Status")
    table.add_column("Due")
    table.add_column("Contributors")
    for task in project.tasks:
        if task.done:
            status = "[green]done[/green]"
        elif task.is_overdue():
            status = "[red]overdue[/red]"
        else:
            status = "[yellow]open[/yellow]"
        people = ", ".join(user.name for user in task.contributors) or "-"
        table.add_row(_text(task.title), status, format_date(task.due), _text(people))
    console.print(table)
