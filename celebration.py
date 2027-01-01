"""Kutlama görseli: önce Reve API, ona ulaşılamazsa Pillow ile yerel rozet."""

import asyncio
import base64
import binascii
import io
import textwrap

import aiohttp
from PIL import Image, ImageDraw, ImageFont

REVE_URL = "https://api.reve.com/v1/image/create"
REVE_TIMEOUT = aiohttp.ClientTimeout(total=90)


class ReveError(Exception):
    """Reve API'den görsel alınamadı."""


def build_prompt(description: str) -> str:
    return (
        "A small, cheerful achievement badge celebrating a completed team task. "
        f'The badge illustrates this task: "{description}". '
        "Flat vector style, bright colors, confetti, centered, simple background."
    )


async def generate_with_reve(description: str, api_key: str | None, url: str = REVE_URL) -> bytes:
    """Reve'den PNG baytlarını alır; her türlü sorunda ReveError verir."""
    if not api_key:
        raise ReveError("REVE_API_KEY is not set")

    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    payload = {"prompt": build_prompt(description), "aspect_ratio": "1:1", "version": "latest"}
    try:
        async with aiohttp.ClientSession(timeout=REVE_TIMEOUT) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status != 200:
                    raise ReveError(f"HTTP {response.status}")
                data = await response.json()
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
        raise ReveError(f"request failed: {type(error).__name__}") from error

    # Reve, içerik ihlalini 200 durum koduyla da bildirebilir.
    if data.get("content_violation"):
        raise ReveError("content policy violation")
    try:
        image = base64.b64decode(data["image"], validate=True)
        return await asyncio.to_thread(_to_png, image)
    except (KeyError, TypeError, binascii.Error, OSError) as error:
        raise ReveError("response did not contain a valid image") from error


def _to_png(image: bytes) -> bytes:
    """Gelen biçim ne olursa olsun (PNG, WebP...) PNG'ye çevirir."""
    output = io.BytesIO()
    Image.open(io.BytesIO(image)).save(output, format="PNG")
    return output.getvalue()


def draw_local_badge(description: str) -> bytes:
    """İnternet gerektirmeyen yedek rozet."""
    image = Image.new("RGB", (512, 512), "#5865F2")
    draw = ImageDraw.Draw(image)
    draw.ellipse((36, 36, 476, 476), fill="#FEE75C", outline="white", width=12)
    draw.line((196, 145, 240, 189, 324, 95), fill="#2D7D46", width=24, joint="curve")

    center = 256
    draw.text((center, 235), "COMPLETED!", font=_font(44), fill="#23272A", anchor="mm")
    lines = textwrap.wrap(description, width=24, max_lines=4, placeholder="...")
    draw.multiline_text(
        (center, 325), "\n".join(lines), font=_font(26), fill="#23272A",
        anchor="mm", align="center", spacing=8,
    )

    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _font(size: int) -> ImageFont.ImageFont:
    # Türkçe karakterleri içeren yaygın fontlar; hiçbiri yoksa Pillow'un fontu.
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)
