"""SQLite persistence tests (temp DB file)."""

import tempfile
from pathlib import Path

from learning import ErrorEvent
from persistence import Store
from roles import Role, User


def _store(tmp: str) -> Store:
    return Store(Path(tmp) / "test.db")


def test_seed_users_and_login_data():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        users = store.load_users()
        assert len(users) >= 3
        ids = {u.user_id for u in users}
        assert "admin" in ids and "emp1" in ids


def test_upsert_and_reload_user():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        store.upsert_user(User("tech1", "Tech One", Role.OPERATOR, "9999"))
        users = {u.user_id: u for u in store.load_users()}
        assert users["tech1"].pin == "9999"
        assert users["tech1"].role == Role.OPERATOR


def test_learning_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        store.save_learning_event(ErrorEvent(
            time_s=1.5, kind="STALL", source="robot", bot_id="BOT-1",
            detail="test", severity=3,
        ))
        store.save_learning_event(ErrorEvent(
            time_s=2.0, kind="MANUAL_REPORT", source="human", severity=2,
        ))
        events = store.load_learning_events()
        assert len(events) == 2
        assert events[0].kind == "STALL"
        state = store.load_learning_state()
        assert len(state.events) == 2
        assert state.source_counts["robot"] == 1


def test_shift_run_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        record = {
            "system": "AutoStore", "autonomy": 50, "seed": 42,
            "score": 100, "completed": 8, "missed": 1, "ai": 3, "minutes": 3,
        }
        row_id = store.save_shift_run(record, user_id="admin")
        assert row_id >= 1
        runs = store.load_shift_runs()
        assert len(runs) == 1
        assert runs[0]["score"] == 100
        assert runs[0]["_user_id"] == "admin"


def test_audit_log():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        store.audit("login", "admin", "ok")
        store.audit("logout", "admin")
        rows = store.recent_audit()
        assert len(rows) >= 2
        assert rows[0]["action"] == "logout"


def test_batch_learning_events():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        batch = [
            ErrorEvent(time_s=float(i), kind="STALL", source="robot", severity=2)
            for i in range(50)
        ]
        n = store.save_learning_events(batch)
        assert n == 50
        assert len(store.load_learning_events(limit=100)) == 50


def test_wal_and_optimize():
    with tempfile.TemporaryDirectory() as tmp:
        store = _store(tmp)
        info = store.optimize()
        assert info["journal_mode"].upper() == "WAL"
        # NORMAL is often reported as 1
        assert info["synchronous"] in {"1", "NORMAL", "normal"}
