"""Isometric geometry helpers for the warehouse scene."""

from __future__ import annotations


def position(index, origin_x, floor_y, tile_x, tile_y):
    col, row = index % 4, index // 4
    return origin_x + (col - row) * tile_x, floor_y + (col + row) * tile_y


def polygon(canvas, points, **options):
    canvas.create_polygon(*(v for p in points for v in p), **options)


def draw_header(canvas, profile, width):
    canvas.create_rectangle(0, 0, width, 36, fill="#0e1a2c", outline="")
    canvas.create_text(
        14, 18, text=f"ISOMETRISCH  ·  {profile.architecture}  ·  vergrößerter Cube",
        anchor="w", fill="#c5d4e4", font=("TkDefaultFont", 10, "bold"),
    )


def draw_floor(canvas, slots, state, origin_x, floor_y, tile_x, tile_y):
    from warehouse import location_name

    for index in slots:
        x, y = position(index, origin_x, floor_y, tile_x, tile_y)
        shade = "#1a2d44" if (index // 4 + index % 4) % 2 else "#152538"
        polygon(
            canvas,
            [(x, y - tile_y), (x + tile_x, y), (x, y + tile_y), (x - tile_x, y)],
            fill=shade, outline="#3a5670",
        )
        canvas.create_text(
            x, y + 11, text=location_name(index, state.system_key),
            fill="#7a91a8", font=("TkDefaultFont", 8),
        )
