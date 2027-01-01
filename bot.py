"""Küçük ekipler için görev yöneticisi Discord botu."""

import io
import logging
import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

from celebration import ReveError, draw_local_badge, generate_with_reve
from database import Task, TaskDatabase, TaskError

BASE_DIR = Path(__file__).parent
IMAGES_DIR = BASE_DIR / "images"
MESSAGE_LIMIT = 2000  # Discord'un mesaj başına karakter sınırı

# Pozitif ve SQLite'ın saklayabileceği büyüklükte bir tam sayı.
TaskId = commands.Range[int, 1, 2**63 - 1]

log = logging.getLogger("task_manager_bot")


def format_task(task: Task) -> str:
    return f"{task.id}: {task.description} (Completed: {'✅' if task.completed else '❎'})"


def split_messages(lines: list[str], limit: int = MESSAGE_LIMIT) -> list[str]:
    """Satırları, hiçbiri sınırı aşmayan mesajlara böler."""
    messages = [lines[0]]
    for line in lines[1:]:
        if len(messages[-1]) + 1 + len(line) <= limit:
            messages[-1] += "\n" + line
        else:
            messages.append(line)
    return messages


class TaskCommands(commands.Cog, name="Tasks"):
    def __init__(self, database: TaskDatabase, reve_api_key: str | None, images_dir: Path):
        self.database = database
        self.reve_api_key = reve_api_key
        self.images_dir = images_dir

    @commands.command()
    async def add_task(self, ctx: commands.Context, *, description: str):
        """Yeni görev ekler."""
        self.database.add_task(description)
        await ctx.send("Task added! To list all tasks use !show_tasks")

    @commands.command()
    async def delete_task(self, ctx: commands.Context, task_id: TaskId):
        """Görevi siler."""
        self.database.delete_task(task_id)
        await ctx.send(f"Task {task_id} deleted.")

    @commands.command()
    async def show_tasks(self, ctx: commands.Context):
        """Bütün görevleri listeler."""
        tasks = self.database.list_tasks()
        if not tasks:
            await ctx.send("You have no tasks.")
            return
        lines = ["Here is the list of tasks.", *map(format_task, tasks)]
        for message in split_messages(lines):
            await ctx.send(message)

    @commands.command()
    async def complete_task(self, ctx: commands.Context, task_id: TaskId):
        """Görevi tamamlandı olarak işaretler ve kullanıcıyı kutlar."""
        task = self.database.complete_task(task_id)
        await ctx.send(
            f"Task {task.id} marked as completed.\n"
            f"🎉 Congratulations {ctx.author.mention}, you finished \"{task.description}\"! "
            f"Use !celebrate {task.id} to get a badge.",
            allowed_mentions=discord.AllowedMentions(
                everyone=False, roles=False, users=[ctx.author]
            ),
        )

    @commands.command()
    @commands.cooldown(1, 15, commands.BucketType.user)  # Her görsel ücretli bir API çağrısı.
    async def celebrate(self, ctx: commands.Context, task_id: TaskId):
        """Tamamlanan görev için kutlama rozeti üretir."""
        task = self.database.get_task(task_id)
        if not task.completed:
            ctx.command.reset_cooldown(ctx)
            await ctx.send(f"Task {task.id} is not completed yet. Use !complete_task {task.id} first.")
            return

        async with ctx.typing():
            text = f"🏅 A badge for task {task.id}: {task.description}"
            try:
                image = await generate_with_reve(task.description, self.reve_api_key)
            except ReveError as error:
                log.warning("Reve API kullanılamadı: %s", error)
                image = draw_local_badge(task.description)
                text += "\n(Reve API is unavailable, so this badge was drawn locally.)"

            filename = f"task_{task.id}.png"
            self.images_dir.mkdir(exist_ok=True)
            (self.images_dir / filename).write_bytes(image)
            await ctx.send(text, file=discord.File(io.BytesIO(image), filename=filename))


class TaskManagerBot(commands.Bot):
    def __init__(
        self,
        database: TaskDatabase,
        reve_api_key: str | None = None,
        images_dir: Path = IMAGES_DIR,
    ):
        intents = discord.Intents.default()
        intents.message_content = True  # "!" komutlarını okuyabilmek için gerekli.
        super().__init__(
            command_prefix="!",
            intents=intents,
            # Görev açıklamasına yazılan @everyone kimseyi etiketlemesin.
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.task_commands = TaskCommands(database, reve_api_key, images_dir)

    async def setup_hook(self):
        await self.add_cog(self.task_commands)

    async def on_ready(self):
        log.info("%s olarak giriş yapıldı.", self.user)

    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        """Bütün komut hatalarını tek yerde kullanıcı mesajına çevirir."""
        cause = getattr(error, "original", error)
        if ctx.command and isinstance(cause, (TaskError, commands.UserInputError)):
            ctx.command.reset_cooldown(ctx)  # Hatalı kullanım bekleme süresi başlatmasın.
        if isinstance(error, commands.CommandNotFound):
            await ctx.send("Unknown command. Use !help to see all commands.")
        elif isinstance(cause, TaskError):
            await ctx.send(str(cause))
        elif isinstance(error, commands.UserInputError):
            usage = f"!{ctx.command.qualified_name} {ctx.command.signature}"
            await ctx.send(f"Invalid command usage. Correct usage: {usage}")
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"Please wait {error.retry_after:.0f} seconds and try again.")
        else:
            log.error("Beklenmeyen hata", exc_info=cause)
            await ctx.send("Something went wrong. Please try again later.")


def main():
    load_dotenv(BASE_DIR / ".env")
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise SystemExit("DISCORD_TOKEN bulunamadı. .env.example dosyasını .env olarak kopyalayıp doldurun.")
    bot = TaskManagerBot(TaskDatabase(BASE_DIR / "tasks.db"), os.getenv("REVE_API_KEY"))
    bot.run(token, root_logger=True)


if __name__ == "__main__":
    main()
