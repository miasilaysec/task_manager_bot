from bot import MESSAGE_LIMIT


def test_list_is_empty_at_first(database):
    assert database.list_tasks() == []


def test_list_is_ordered_by_id(database):
    tasks = [database.add_task(name) for name in ("b", "a", "c")]
    assert database.list_tasks() == tasks


async def test_command_without_tasks(run):
    assert await run("!show_tasks") == ["You have no tasks."]


async def test_command_shows_status(run, database):
    database.add_task("first_task")
    database.add_task("another_task")
    database.complete_task(2)
    assert await run("!show_tasks") == [
        "Here is the list of tasks.\n"
        "1: first_task (Completed: ❎)\n"
        "2: another_task (Completed: ✅)"
    ]


async def test_long_list_is_split_into_messages(run, database):
    for _ in range(30):
        database.add_task("x" * 200)
    messages = await run("!show_tasks")
    assert len(messages) > 1
    assert all(len(message) <= MESSAGE_LIMIT for message in messages)
    assert "\n".join(messages).count("Completed:") == 30


async def test_unknown_command(run):
    assert await run("!nope") == ["Unknown command. Use !help to see all commands."]
