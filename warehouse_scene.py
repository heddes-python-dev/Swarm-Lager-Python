"""Isometric warehouse scene orchestrator (≤150 lines)."""

from __future__ import annotations

from scene_bots import _draw_bots, draw_bots, draw_ports
from scene_geom import draw_floor, draw_header
from scene_hud import draw_ai_hud
from scene_structure import draw_bins_on_slots, draw_grid_rails, draw_shelf_frame
from systems import SYSTEMS

# Re-export for tests
__all__ = ["draw_scene", "_draw_bots"]


def draw_scene(canvas, state, learning=None, scale=1.0):
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width < 160 or height < 180:
        return
    scale = max(0.5, min(2.5, float(scale or 1.0)))
    profile = SYSTEMS[state.system_key]
    tile_x = max(26, min(48, (width - 100) / 6.5)) * scale
    tile_y = tile_x * 0.52
    box_h = max(13, min(24, (height - 200) / max(3, profile.stack_height))) * scale
    origin_x = width * 0.50
    floor_y = max(175, int(height * 0.28) + 10)

    draw_header(canvas, profile, width)
    slots = sorted(range(16), key=lambda i: i // 4 + i % 4)
    draw_floor(canvas, slots, state, origin_x, floor_y, tile_x, tile_y)

    if profile.architecture not in {"Cube-Grid", "Hochdichtes Grid"}:
        draw_shelf_frame(canvas, origin_x, floor_y, tile_x, tile_y, box_h, profile.stack_height)
    draw_bins_on_slots(canvas, state, slots, origin_x, floor_y, tile_x, tile_y, box_h)
    if profile.architecture in {"Cube-Grid", "Hochdichtes Grid"}:
        draw_grid_rails(canvas, slots, origin_x, floor_y, tile_x, tile_y, box_h, profile.stack_height)

    draw_ports(canvas, state, width, height)
    draw_bots(canvas, state, width, height, origin_x, floor_y, tile_x, tile_y, box_h)
    draw_ai_hud(canvas, state, learning, width, height)
    canvas.create_text(
        width - 12, 14, text="CUBE · GREIFARME · KI",
        anchor="ne", fill="#35e0c1", font=("TkDefaultFont", 9, "bold"),
    )
