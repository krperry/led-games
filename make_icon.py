"""Makes assets/icon.ico and icon.png: a small grid of lights.

    uv run make_icon.py
"""
import io
import struct
from pathlib import Path

import pygame

SIZES = (16, 32, 48, 256)
GRID = ("r.r", ".y.", "r.r")
COLORS = {"r": (255, 54, 60), "y": (255, 214, 64), ".": (96, 40, 48)}


def draw_icon(surface: pygame.Surface) -> None:
    pygame.draw.rect(surface, (10, 9, 12), (0, 0, 1024, 1024),
                     border_radius=180)
    pygame.draw.rect(surface, (120, 170, 210), (0, 0, 1024, 1024), 48,
                     border_radius=180)
    for y, row in enumerate(GRID):
        for x, light in enumerate(row):
            pygame.draw.circle(surface, COLORS[light],
                               (242 + x * 270, 242 + y * 270), 112)


def main() -> None:
    big = pygame.Surface((1024, 1024), pygame.SRCALPHA)
    draw_icon(big)
    pictures = []
    for size in SIZES:
        file = io.BytesIO()
        pygame.image.save(pygame.transform.smoothscale(big, (size, size)),
                          file, "icon.png")
        pictures.append(file.getvalue())
    # An icon file is a short list of sizes followed by the PNG pictures.
    data = struct.pack("<HHH", 0, 1, len(SIZES))
    start = len(data) + 16 * len(SIZES)
    for size, picture in zip(SIZES, pictures):
        data += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32,
                            len(picture), start)
        start += len(picture)
    assets = Path(__file__).parent / "assets"
    (assets / "icon.ico").write_bytes(data + b"".join(pictures))
    (assets / "icon.png").write_bytes(pictures[-1])


if __name__ == "__main__":
    main()
