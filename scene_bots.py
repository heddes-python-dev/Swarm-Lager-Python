"""Ports, workers and swarm bots on the isometric scene."""

from __future__ import annotations

from scene_geom import polygon, position
from systems import SYSTEMS


def draw_worker(canvas, x, y, enabled):
    color = "#ffc857" if enabled else "#536477"
    canvas.create_oval(x - 5, y - 20, x + 5, y - 10, fill=color, outline="")
    canvas.create_line(x, y - 10, x, y + 4, fill=color, width=3)
    canvas.create_line(x, y - 6, x - 7, y + 2, fill=color, width=2)
    canvas.create_line(x, y - 6, x + 7, y + 2, fill=color, width=2)


def draw_station_arm(canvas, x, y, active=False):
    col = "#35e0c1" if active else "#5a7a90"
    canvas.create_rectangle(x - 4, y - 36, x + 4, y + 4, fill="#24384c", outline=col, width=1)
    canvas.create_line(x, y - 28, x + 22, y - 18, fill=col, width=3)
    canvas.create_line(x + 22, y - 18, x + 28, y - 6, fill=col, width=3)
    canvas.create_line(x + 26, y - 6, x + 22, y + 2, fill="#ffc857", width=2)
    canvas.create_line(x + 30, y - 6, x + 34, y + 2, fill="#ffc857", width=2)


def draw_ports(canvas, state, width, height):
    count = SYSTEMS[state.system_key].ports
    y = height - 48
    for index in range(count):
        x = width / 2 + (index - (count - 1) / 2) * 110
        canvas.create_rectangle(
            x - 40, y - 16, x + 40, y + 14,
            fill="#1e3348", outline="#35e0c1", width=2,
        )
        canvas.create_line(x - 30, y, x + 30, y, fill="#9bb0c4", width=4)
        canvas.create_rectangle(x - 36, y - 14, x + 36, y - 10, fill="#35e0c1", outline="")
        canvas.create_text(
            x, y + 26, text=f"PORT {index + 1}", fill="#c5d4e4",
            font=("TkDefaultFont", 8, "bold"),
        )
        draw_worker(canvas, x + 52, y - 2, state.policy.human_roles["PICK"])
        if state.policy.robot_roles.get("PORT_PICK"):
            draw_station_arm(canvas, x - 48, y - 8, active=state.human_busy > 0)


def draw_gripper_arm(canvas, x, y, extended=True, color="#d4fff7"):
    if extended:
        canvas.create_line(x, y, x + 18, y - 14, fill=color, width=3)
        canvas.create_line(x + 18, y - 14, x + 28, y - 4, fill=color, width=3)
        canvas.create_oval(x + 26, y - 6, x + 32, y, fill="#ffc857", outline="")
        canvas.create_line(x + 29, y - 1, x + 24, y + 8, fill="#ffc857", width=2)
        canvas.create_line(x + 29, y - 1, x + 36, y + 8, fill="#ffc857", width=2)
        canvas.create_rectangle(x + 25, y + 4, x + 35, y + 10, fill="#2a6b76", outline="#35e0c1")
    else:
        canvas.create_line(x, y, x + 8, y - 10, fill=color, width=2)
        canvas.create_line(x + 8, y - 10, x + 4, y - 16, fill=color, width=2)
        canvas.create_oval(x + 2, y - 18, x + 8, y - 12, fill="#ffc857", outline="")


def draw_bot(canvas, x, y, bot):
    if bot.failure_remaining:
        color = "#e74c3c"
    elif bot.charging:
        color = "#ffc857"
    elif bot.battery <= 20:
        color = "#ff8a5b"
    else:
        color = "#35e0c1"
    canvas.create_oval(x - 16, y + 2, x + 16, y + 10, fill="#07111e", outline="")
    canvas.create_oval(x - 12, y + 1, x - 5, y + 8, fill="#6b8298", outline="")
    canvas.create_oval(x + 5, y + 1, x + 12, y + 8, fill="#6b8298", outline="")
    polygon(
        canvas,
        [(x - 14, y - 4), (x, y - 12), (x + 14, y - 4), (x, y + 2)],
        fill=color, outline="#e8fffb",
    )
    canvas.create_rectangle(x - 14, y - 4, x, y + 2, fill="#1a9a90", outline="#0a1928")
    canvas.create_oval(x - 3, y - 11, x + 3, y - 5, fill="#f4fbff", outline="")
    canvas.create_text(x, y + 16, text=bot.bot_id, fill="#edf5f7", font=("TkDefaultFont", 7, "bold"))
    if bot.busy and not bot.charging and not bot.failure_remaining:
        draw_gripper_arm(canvas, x, y - 10, extended=True)
    else:
        draw_gripper_arm(canvas, x, y - 10, extended=False, color="#7a9aab")


def draw_bots(canvas, state, width, height, ox, fy, tx, ty, box_h):
    profile = SYSTEMS[state.system_key]
    grid = profile.architecture in {"Cube-Grid", "Hochdichtes Grid"}
    canvas.create_rectangle(
        10, height - 62, 108, height - 10, fill="#142536", outline="#5a7a90", width=2,
    )
    canvas.create_text(
        59, height - 54, text="LADESTATION", fill="#aab9ca",
        font=("TkDefaultFont", 7, "bold"),
    )
    canvas.create_text(
        width - 12, height - 58, text="PARK", anchor="ne",
        fill="#6b8298", font=("TkDefaultFont", 7, "bold"),
    )
    charging_index = park_index = 0
    for index, bot in enumerate(state.bots):
        if bot.charging:
            x, y = 36 + charging_index % 2 * 42, height - 28
            charging_index += 1
        else:
            slot = bot.destination_slot if bot.busy and bot.destination_slot is not None else bot.location_slot
            if bot.busy and bot.route_lane and (
                bot.route_lane == "Port" or str(bot.route_lane).startswith("Port")
            ):
                ports = profile.ports
                x = width / 2 + (index % ports - (ports - 1) / 2) * 110
                y = height - 72
            elif slot is not None and 0 <= slot < 16:
                x, y = position(slot, ox, fy, tx, ty)
                y = y - profile.stack_height * box_h - 8
            elif bot.busy and bot.route_lane:
                lane_text = bot.route_lane.rsplit(" ", 1)[-1]
                lane = int(lane_text) if lane_text.isdecimal() else 1
                if grid:
                    approx = min(15, max(0, (lane - 1) * 4 + (index % 4)))
                    x, y = position(approx, ox, fy, tx, ty)
                    y = y - profile.stack_height * box_h - 8
                else:
                    x, y = ox + (lane - 2.5) * tx, fy + 6 * ty + 14
            else:
                x = width - 36 - park_index * 48
                y = height - 28
                park_index += 1
        x = max(20, min(width - 20, x))
        y = max(50, min(height - 18, y))
        draw_bot(canvas, x, y, bot)


# Alias for tests that import private name
_draw_bots = draw_bots
