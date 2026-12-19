import pytest

from pm_cli.cli import main


@pytest.fixture
def run(data_file, capsys):
    """Run the CLI against a temp data file; returns (exit_code, stdout, stderr)."""

    def runner(*args):
        code = main(["--data-file", str(data_file), *args])
        captured = capsys.readouterr()
        return code, captured.out, captured.err

    return runner


def test_no_command_shows_help(run):
    code, out, _ = run()
    assert code == 0
    assert "add-user" in out and "examples" in out


def test_add_and_list_users(run):
    assert run("add-user", "--name", "Alex")[0] == 0
    code, out, _ = run("list-users")
    assert code == 0 and "Alex" in out


def test_list_users_when_empty(run):
    assert "No users yet" in run("list-users")[1]


def test_full_workflow(run):
    run("add-user", "--name", "Alex")
    run("add-project", "--user", "Alex", "--title", "CLI Tool")
    code, out, _ = run(
        "add-task", "--project", "CLI Tool", "--title", "Build", "--due", "2099-01-01", "--assign", "Alex"
    )
    assert code == 0 and "added" in out

    code, out, _ = run("complete-task", "--project", "CLI Tool", "--task", "Build")
    assert code == 0 and "complete" in out

    code, out, _ = run("list-projects", "--user", "Alex")
    assert "CLI Tool" in out and "100%" in out

    code, out, _ = run("show-project", "--project", "CLI Tool")
    assert "Build" in out and "done" in out


def test_search_projects_command(run):
    run("add-user", "--name", "Alex")
    run("add-project", "--user", "Alex", "--title", "CLI Tool")
    assert "CLI Tool" in run("search-projects", "--query", "cli")[1]
    assert "No projects match" in run("search-projects", "--query", "zebra")[1]


def test_errors_return_code_1_and_message_on_stderr(run):
    code, out, err = run("add-project", "--user", "Ghost", "--title", "P")
    assert code == 1
    assert "Ghost" in err and "not found" in err
    assert out == ""


def test_duplicate_user_reports_error(run):
    run("add-user", "--name", "Alex")
    code, _, err = run("add-user", "--name", "alex")
    assert code == 1 and "already exists" in err


def test_edit_commands(run):
    run("add-user", "--name", "Alex")
    run("add-project", "--user", "Alex", "--title", "Old")
    run("add-task", "--project", "Old", "--title", "Build")
    assert run("edit-project", "--project", "Old", "--new-title", "New")[0] == 0
    assert run("edit-task", "--project", "New", "--task", "Build", "--due", "2099-05-05")[0] == 0
    assert run("edit-project", "--project", "New")[0] == 1  # nothing to change


def test_assign_task_command(run):
    run("add-user", "--name", "Alex")
    run("add-user", "--name", "Sam")
    run("add-project", "--user", "Alex", "--title", "P")
    run("add-task", "--project", "P", "--title", "Build")
    assert run("assign-task", "--project", "P", "--task", "Build", "--user", "Sam")[0] == 0
    assert "Sam" in run("show-project", "--project", "P")[1]


def test_missing_required_argument_exits_with_usage_error(data_file):
    with pytest.raises(SystemExit) as exc:
        main(["--data-file", str(data_file), "add-user"])
    assert exc.value.code == 2


def test_markup_characters_in_names_are_printed_literally(run):
    run("add-user", "--name", "[bold]Alex[/bold]")
    assert "[bold]Alex[/bold]" in run("list-users")[1]


def test_corrupt_data_file_gives_friendly_error(data_file, run):
    data_file.write_text("{broken")
    code, _, err = run("list-users")
    assert code == 1 and "not valid JSON" in err


def test_verbose_flag_is_accepted(run):
    assert run("-v", "list-users")[0] == 0
