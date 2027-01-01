import itertools
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from discord.ext import commands

from bot import TaskManagerBot
from database import TaskDatabase

# Bekleme süresi kullanıcı bazlı olduğundan her test ayrı bir kullanıcıyla çalışır.
user_ids = itertools.count(1)


@pytest.fixture
def database(tmp_path):
    """Her test kendi geçici veritabanını kullanır; gerçek tasks.db'ye dokunulmaz."""
    return TaskDatabase(tmp_path / "test.db")


@pytest.fixture
async def run(database, tmp_path, monkeypatch):
    """Kanala yazılmış gibi komut çalıştırır ve botun cevaplarını döndürür.

    Discord'a bağlanmaz: yalnız mesaj gönderme kısmı taklit edilir; komutun
    ayrıştırılması, sayı dönüşümü ve hata yönetimi gerçek koddan geçer.
    """
    bot = TaskManagerBot(database, reve_api_key="test-key", images_dir=tmp_path / "images")
    bot._connection.user = MagicMock(id=999)  # Giriş yapılmış gibi botun kimliği.
    errors = []
    await bot.setup_hook()
    monkeypatch.setattr(bot, "dispatch", lambda *args: errors.append(args))
    send = AsyncMock()
    monkeypatch.setattr(commands.Context, "send", send)
    monkeypatch.setattr(commands.Context, "typing", lambda self: AsyncMock())
    user_id = next(user_ids)

    async def run_command(content: str) -> list[str]:
        send.reset_mock()
        errors.clear()
        message = MagicMock(spec=discord.Message)
        message.content = content
        message.author.bot = False
        message.author.id = user_id
        message.author.mention = "<@1>"
        message.created_at = datetime.now(timezone.utc)
        message.edited_at = None
        await bot.process_commands(message)
        for event, *args in list(errors):
            if event == "command_error":
                await bot.on_command_error(*args)
        return [call.args[0] for call in send.await_args_list]

    run_command.send = send
    return run_command
