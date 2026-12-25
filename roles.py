"""Role model for warehouse software: Admin, Mitarbeiter, Operator.

Simple session-based access (no password crypto – training/demo only).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Role(str, Enum):
    ADMIN = "ADMIN"
    MITARBEITER = "MITARBEITER"
    OPERATOR = "OPERATOR"  # Robotik / Leitstand


ROLE_LABELS = {
    Role.ADMIN: "Administrator",
    Role.MITARBEITER: "Mitarbeitende:r",
    Role.OPERATOR: "Operator / Leitstand",
}

# What each role may do
PERMISSIONS = {
    Role.ADMIN: {
        "start_shift", "configure_policy", "choose_system", "view_metrics",
        "view_fleet", "view_activity", "view_soll_ist", "manage_users",
        "inject_fault", "view_learning", "charge_bots", "rebalance",
        "delivery", "work_task", "admin_panel",
    },
    Role.OPERATOR: {
        "start_shift", "view_metrics", "view_fleet", "view_activity",
        "view_soll_ist", "inject_fault", "view_learning", "charge_bots",
        "rebalance", "delivery",
    },
    Role.MITARBEITER: {
        "work_task", "delivery", "view_soll_ist", "view_activity",
    },
}


@dataclass
class User:
    user_id: str
    display_name: str
    role: Role
    pin: str = "0000"  # demo only


DEFAULT_USERS = [
    User("admin", "Admin", Role.ADMIN, "1234"),
    User("emp1", "Alex (Kommission)", Role.MITARBEITER, "1111"),
    User("op1", "Sam (Leitstand)", Role.OPERATOR, "2222"),
]


@dataclass
class Session:
    user: User | None = None
    users: list[User] = field(default_factory=lambda: list(DEFAULT_USERS))

    @property
    def role(self) -> Role | None:
        return self.user.role if self.user else None

    @property
    def label(self) -> str:
        if not self.user:
            return "Nicht angemeldet"
        return f"{self.user.display_name} · {ROLE_LABELS[self.user.role]}"

    def can(self, permission: str) -> bool:
        if not self.user:
            return False
        return permission in PERMISSIONS.get(self.user.role, set())

    def login(self, user_id: str, pin: str) -> bool:
        for user in self.users:
            if user.user_id == user_id and user.pin == pin:
                self.user = user
                return True
        return False

    def logout(self) -> None:
        self.user = None
