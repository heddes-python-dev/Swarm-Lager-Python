"""AI learning phase HUD overlay."""

from __future__ import annotations


def draw_ai_hud(canvas, state, learning, width, height):
    panel_w, panel_h = 220, 118
    x0, y0 = max(12, width - panel_w - 14), 44
    canvas.create_rectangle(
        x0, y0, x0 + panel_w, y0 + panel_h,
        fill="#0f1c2e", outline="#35e0c1", width=1,
    )
    canvas.create_text(
        x0 + 10, y0 + 12, text="KI · LERNPHASEN", anchor="w",
        fill="#35e0c1", font=("TkDefaultFont", 9, "bold"),
    )
    auto = state.policy.autonomy
    canvas.create_rectangle(x0 + 10, y0 + 24, x0 + panel_w - 10, y0 + 32, fill="#1a2d44", outline="")
    fill_w = int((panel_w - 20) * max(0, min(100, auto)) / 100)
    bar_color = "#35e0c1" if auto >= 50 else "#ffc857" if auto >= 25 else "#6b8298"
    canvas.create_rectangle(x0 + 10, y0 + 24, x0 + 10 + fill_w, y0 + 32, fill=bar_color, outline="")
    canvas.create_text(
        x0 + 10, y0 + 42, text=f"Autonomie {auto}%",
        anchor="w", fill="#c5d4e4", font=("TkDefaultFont", 8),
    )
    phases = ["Obs", "Det", "Sug", "Adp", "Stab"]
    idx = progress = 0
    phase_name = "Beobachten"
    if learning is not None:
        idx = learning.phase_index() if hasattr(learning, "phase_index") else 0
        progress = float(getattr(learning, "phase_progress", 0) or 0)
        phase_name = learning.phase_label() if hasattr(learning, "phase_label") else "—"
    for i, label in enumerate(phases):
        cx = x0 + 22 + i * 38
        cy = y0 + 62
        on = i <= idx
        current = i == idx
        fill = "#35e0c1" if on else "#2a3d52"
        outline = "#ffc857" if current else fill
        canvas.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, fill=fill, outline=outline, width=2)
        canvas.create_text(cx, cy + 14, text=label, fill="#8aa0b3", font=("TkDefaultFont", 6))
        if i < 4:
            canvas.create_line(cx + 8, cy, cx + 30, cy, fill="#3a5570", width=1)
    canvas.create_rectangle(x0 + 10, y0 + 88, x0 + panel_w - 10, y0 + 94, fill="#1a2d44", outline="")
    pw = int((panel_w - 20) * max(0, min(100, progress)) / 100)
    canvas.create_rectangle(x0 + 10, y0 + 88, x0 + 10 + pw, y0 + 94, fill="#7ec8b8", outline="")
    canvas.create_text(
        x0 + 10, y0 + 108, text=f"{phase_name} · {progress:.0f}%",
        anchor="w", fill="#a8c5b8", font=("TkDefaultFont", 7),
    )
