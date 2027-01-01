"""Görevlerin SQLite'ta saklandığı katman. Discord hakkında hiçbir şey bilmez."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

MAX_DESCRIPTION_LENGTH = 200


class TaskError(Exception):
    """Görev işlemlerindeki beklenen hataların ortak sınıfı."""


class InvalidDescriptionError(TaskError):
    """Açıklama boş ya da çok uzun."""


class TaskNotFoundError(TaskError):
    def __init__(self, task_id: int):
        super().__init__(f"Task {task_id} not found.")


class TaskAlreadyCompletedError(TaskError):
    def __init__(self, task_id: int):
        super().__init__(f"Task {task_id} is already completed.")


@dataclass(frozen=True)
class Task:
    id: int
    description: str
    completed: bool


class TaskDatabase:
    def __init__(self, path: str | Path):
        self.path = path
        with self._connect() as connection:
            # AUTOINCREMENT: silinen bir görevin numarası yeni göreve verilmez.
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0
                )
                """
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Bağlantı açar; başarıda commit, hatada rollback yapar ve hep kapatır."""
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:  # sqlite3'te bu blok commit/rollback yapar, kapatmaz.
                yield connection
        finally:
            connection.close()

    def add_task(self, description: str) -> Task:
        description = description.strip()
        if not description:
            raise InvalidDescriptionError("Task description cannot be empty.")
        if len(description) > MAX_DESCRIPTION_LENGTH:
            raise InvalidDescriptionError(
                f"Task description cannot be longer than {MAX_DESCRIPTION_LENGTH} characters."
            )
        with self._connect() as connection:
            # "?" yer tutucusu SQL injection'ı önler.
            cursor = connection.execute(
                "INSERT INTO tasks (description) VALUES (?)", (description,)
            )
        return Task(cursor.lastrowid, description, completed=False)

    def get_task(self, task_id: int) -> Task:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, description, completed FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        if row is None:
            raise TaskNotFoundError(task_id)
        return self._to_task(row)

    def list_tasks(self) -> list[Task]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, description, completed FROM tasks ORDER BY id"
            ).fetchall()
        return [self._to_task(row) for row in rows]

    def delete_task(self, task_id: int) -> None:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cursor.rowcount == 0:
            raise TaskNotFoundError(task_id)

    def complete_task(self, task_id: int) -> Task:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE tasks SET completed = 1 WHERE id = ? AND completed = 0", (task_id,)
            )
        task = self.get_task(task_id)  # Görev yoksa TaskNotFoundError verir.
        if cursor.rowcount == 0:
            raise TaskAlreadyCompletedError(task_id)
        return task

    @staticmethod
    def _to_task(row: sqlite3.Row) -> Task:
        return Task(row["id"], row["description"], bool(row["completed"]))
