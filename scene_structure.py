"""Bins, shelves and grid rails."""

from __future__ import annotations

from data import ITEMS
from scene_geom import polygon, position


def draw_bin(canvas, x, base_y, half_width, half_depth, height, color, label):
    front = (x, base_y)
    right = (x + half_width, base_y - half_depth)
    back = (x, base_y - 2 * half_depth)
    left = (x - half_width, base_y - half_depth)
    front_top = (x, base_y - height)
    right_top = (right[0], right[1] - height)
    left_top = (left[0], left[1] - height)
    polygon(canvas, [left, front, front_top, left_top], fill="#2a6b76", outline="#0a1928")
    polygon(canvas, [front, right, right_top, front_top], fill="#1b4e5a", outline="#0a1928")
    polygon(canvas, [(x, back[1] - height), right_top, front_top, left_top],
            fill=color, outline="#d0f0e8")
    canvas.create_text(
        x, base_y - height * 0.45, text=label, fill="white",
        font=("TkDefaultFont", 7, "bold"),
    )


def draw_shelf_frame(canvas, ox, fy, tx, ty, height, levels):
    for row in range(4):
        for col in range(5):
            x, y = ox + (col - row) * tx, fy + (col + row) * ty
            canvas.create_line(
                x, y - ty * 0.5, x, y - ty * 0.5 - height * levels,
                fill="#6a8aa0", width=2,
            )
        for level in range(1, levels + 1):
            for col in range(4):
                x1, y1 = ox + (col - row) * tx, fy + (col + row) * ty - level * height
                canvas.create_line(x1, y1, x1 + tx, y1 + ty, fill="#3d5a72", width=1)


def draw_grid_rails(canvas, slots, ox, fy, tx, ty, height, levels):
    top = levels * height + 10
    for index in slots:
        x, y = position(index, ox, fy, tx, ty)
        if index % 4 < 3:
            canvas.create_line(x, y - top, x + tx, y + ty - top, fill="#4a7a92", width=2)
        if index // 4 < 3:
            canvas.create_line(x, y - top, x - tx, y + ty - top, fill="#4a7a92", width=2)


def draw_bins_on_slots(canvas, state, slots, origin_x, floor_y, tile_x, tile_y, box_h):
    for index in slots:
        x, y = position(index, origin_x, floor_y, tile_x, tile_y)
        for level, tote in enumerate(state.stacks[index]):
            item = ITEMS.get(tote.sku)
            color = item.color if item else "#35e0c1"
            draw_bin(
                canvas, x, y - level * box_h,
                tile_x * 0.78, tile_y * 0.78, box_h,
                color, f"{tote.sku[:3]} {tote.qty}",
            )
