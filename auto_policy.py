"""Helpers for fully automated test runs (no human dialogs)."""

from __future__ import annotations

from models import Policy
from policy import AI_FEATURE_LABELS, HUMAN_ROLE_LABELS, ROBOT_ROLE_LABELS


def full_auto_policy(base: Policy | None = None) -> Policy:
    """Policy that runs without human clicks: high autonomy, all AI, all robots."""
    policy = Policy() if base is None else Policy(
        human_roles=dict(base.human_roles),
        robot_roles=dict(base.robot_roles),
        ai_features=dict(base.ai_features),
        autonomy=base.autonomy,
        order_interval=base.order_interval,
        shift_minutes=base.shift_minutes,
        seed=base.seed,
    )
    # Keep human roles True so capable_actor still has fallbacks if robot can't
    for key in HUMAN_ROLE_LABELS:
        policy.human_roles[key] = True
    for key in ROBOT_ROLE_LABELS:
        policy.robot_roles[key] = True
    for key in AI_FEATURE_LABELS:
        policy.ai_features[key] = True
    policy.autonomy = 100
    # Slightly slower arrivals so queue does not overflow during short demos
    if policy.order_interval < 6:
        policy.order_interval = 6
    return policy


def describe_auto() -> str:
    return (
        "Vollautomatik: Autonomie 100 %, alle KI-Funktionen an, alle Robotik-Fähigkeiten an, "
        "Mensch-Workflows werden im Hintergrund ohne Dialog erledigt (auto_humans)."
    )
