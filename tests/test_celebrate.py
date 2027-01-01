"""Gerçek Reve API'ye istek atılmaz; istemci yerel bir sahte sunucuyla denenir."""

import base64
import io

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from PIL import Image

import bot as bot_module
from celebration import ReveError, draw_local_badge, generate_with_reve

PNG = draw_local_badge("test")


@pytest.fixture
async def reve_server():
    """Verilen cevabı döndüren ve gelen isteği kaydeden sahte Reve sunucusu."""
    servers = []

    async def start(body, status=200):
        received = {}

        async def handler(request):
            received["authorization"] = request.headers["Authorization"]
            received["json"] = await request.json()
            return web.json_response(body, status=status)

        app = web.Application()
        app.router.add_post("/create", handler)
        server = TestServer(app)
        await server.start_server()
        servers.append(server)
        return str(server.make_url("/create")), received

    yield start
    for server in servers:
        await server.close()


async def test_reve_request_and_response(reve_server):
    url, received = await reve_server({"image": base64.b64encode(PNG).decode()})
    image = await generate_with_reve("fix bug", "secret", url)
    assert Image.open(io.BytesIO(image)).format == "PNG"
    assert received["authorization"] == "Bearer secret"
    assert "fix bug" in received["json"]["prompt"]


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"message": "no credits"}, 402),
        ({}, 503),
        ({"content_violation": True, "image": "aGk="}, 200),
        ({"image": None}, 200),
        ({"image": "aGk="}, 200),
    ],
)
async def test_reve_failures_raise_reve_error(reve_server, body, status):
    url, _ = await reve_server(body, status)
    with pytest.raises(ReveError):
        await generate_with_reve("fix bug", "secret", url)


async def test_missing_api_key():
    with pytest.raises(ReveError):
        await generate_with_reve("fix bug", None)


async def test_command_sends_reve_image(run, database, monkeypatch, tmp_path):
    async def fake_reve(description, api_key):
        return PNG

    monkeypatch.setattr(bot_module, "generate_with_reve", fake_reve)
    database.add_task("fix bug")
    database.complete_task(1)
    [message] = await run("!celebrate 1")
    assert "fix bug" in message and "locally" not in message
    assert run.send.await_args.kwargs["file"].filename == "task_1.png"
    assert (tmp_path / "images" / "task_1.png").read_bytes() == PNG


async def test_command_falls_back_and_says_so(run, database, monkeypatch):
    async def broken_reve(description, api_key):
        raise ReveError("HTTP 503")

    monkeypatch.setattr(bot_module, "generate_with_reve", broken_reve)
    database.add_task("fix bug")
    database.complete_task(1)
    [message] = await run("!celebrate 1")
    assert "drawn locally" in message
    assert "file" in run.send.await_args.kwargs


async def test_command_requires_completed_task(run, database):
    database.add_task("fix bug")
    [message] = await run("!celebrate 1")
    assert "not completed yet" in message


async def test_command_reports_missing_task(run):
    assert await run("!celebrate 99") == ["Task 99 not found."]


async def test_cooldown_starts_only_after_an_image(run, database, monkeypatch):
    async def fake_reve(description, api_key):
        return PNG

    monkeypatch.setattr(bot_module, "generate_with_reve", fake_reve)
    database.add_task("fix bug")
    await run("!celebrate 99")
    await run("!celebrate abc")
    await run("!celebrate 1")
    database.complete_task(1)
    assert "A badge for task 1" in (await run("!celebrate 1"))[0]
    assert (await run("!celebrate 1"))[0].startswith("Please wait")
