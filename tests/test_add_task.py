import pytest

from database import MAX_DESCRIPTION_LENGTH, InvalidDescriptionError, TaskDatabase


def test_add_task_saves_task(database):
    task = database.add_task("  write report ")
    assert task.description == "write report"
    assert task.completed is False
    assert database.list_tasks() == [task]


def test_tasks_survive_restart(database):
    task = database.add_task("persistent")
    assert TaskDatabase(database.path).list_tasks() == [task]


@pytest.mark.parametrize("description", ["", "   ", "x" * (MAX_DESCRIPTION_LENGTH + 1)])
def test_invalid_description_is_rejected(database, description):
    with pytest.raises(InvalidDescriptionError):
        database.add_task(description)
    assert database.list_tasks() == []


def test_sql_injection_is_stored_as_text(database):
    text = "x'); DROP TABLE tasks; --"
    database.add_task(text)
    assert database.list_tasks()[0].description == text


async def test_command_adds_multi_word_task(run, database):
    assert await run("!add_task ödevi kontrol et") == [
        "Task added! To list all tasks use !show_tasks"
    ]
    assert database.list_tasks()[0].description == "ödevi kontrol et"


async def test_command_without_description_shows_usage(run, database):
    assert await run("!add_task") == [
        "Invalid command usage. Correct usage: !add_task <description>"
    ]
    assert database.list_tasks() == []
