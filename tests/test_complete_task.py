import pytest

from database import TaskAlreadyCompletedError, TaskNotFoundError


def test_complete_task_marks_only_that_task(database):
    database.add_task("first")
    database.add_task("second")
    assert database.complete_task(1).completed is True
    assert [task.completed for task in database.list_tasks()] == [True, False]


def test_complete_missing_task_raises(database):
    with pytest.raises(TaskNotFoundError):
        database.complete_task(99)


def test_complete_twice_raises(database):
    database.add_task("first")
    database.complete_task(1)
    with pytest.raises(TaskAlreadyCompletedError):
        database.complete_task(1)


async def test_command_congratulates_user(run, database):
    database.add_task("write report")
    [message] = await run("!complete_task 1")
    assert message.startswith("Task 1 marked as completed.")
    assert "Congratulations <@1>" in message
    assert "write report" in message
    assert database.get_task(1).completed is True


async def test_command_reports_errors(run, database):
    database.add_task("first")
    database.complete_task(1)
    assert await run("!complete_task 1") == ["Task 1 is already completed."]
    assert await run("!complete_task 2") == ["Task 2 not found."]
