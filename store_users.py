"""User CRUD mixin for Store."""

from __future__ import annotations

from roles import DEFAULT_USERS, Role, User


class UserStoreMixin:
    def _seed_users(self) -> None:
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
            if count:
                return
            conn.executemany(
                "INSERT INTO users (user_id, display_name, role, pin) VALUES (?,?,?,?)",
                [(u.user_id, u.display_name, u.role.value, u.pin) for u in DEFAULT_USERS],
            )

    def load_users(self) -> list[User]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT user_id, display_name, role, pin FROM users ORDER BY user_id"
            ).fetchall()
        return [
            User(r["user_id"], r["display_name"], Role(r["role"]), r["pin"])
            for r in rows
        ]

    def upsert_user(self, user: User) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, display_name, role, pin)
                VALUES (?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET
                    display_name=excluded.display_name,
                    role=excluded.role,
                    pin=excluded.pin
                """,
                (user.user_id, user.display_name, user.role.value, user.pin),
            )

    def delete_user(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
