import pytest

from database import TaskNotFoundError


def test_delete_task_removes_only_that_task(database):
    first = database.add_task("first")
    second = database.add_task("second")
    database.delete_task(first.id)
    assert database.list_tasks() == [second]


def test_delete_missing_task_raises(database):
    with pytest.raises(TaskNotFoundError):
        database.delete_task(99)


def test_deleted_id_is_not_reused(database):
    old = database.add_task("old")
    database.delete_task(old.id)
    assert database.add_task("new").id != old.id


async def test_command_deletes_task(run, database):
    database.add_task("first")
    assert await run("!delete_task 1") == ["Task 1 deleted."]
    assert database.list_tasks() == []


async def test_command_reports_missing_task(run):
    assert await run("!delete_task 99") == ["Task 99 not found."]


@pytest.mark.parametrize("argument", ["", "abc", "-1", "0", "9" * 30])
async def test_command_rejects_invalid_id(run, database, argument):
    database.add_task("safe")
    assert await run(f"!delete_task {argument}") == [
        "Invalid command usage. Correct usage: !delete_task <task_id>"
    ]
    assert len(database.list_tasks()) == 1
