from activity_window import ActivityWindow
from fleet_window import FleetWindow
from learning_window import LearningWindow
from management_console import ManagementConsole
from metrics_window import MetricsWindow
from state_window import StateWindow


class OperationsWindows:
    def __init__(self, parent):
        self.parent = parent
        self.windows = {}
        self.learning = None

    def set_learning(self, learning) -> None:
        self.learning = learning
        for key in ("status", "mgmt", "learning"):
            win = self.windows.get(key)
            if win is not None and win.winfo_exists() and hasattr(win, "set_learning"):
                win.set_learning(learning)

    def show(self, key):
        constructors = {
            "activity": ActivityWindow,
            "fleet": FleetWindow,
            "metrics": MetricsWindow,
            "status": StateWindow,
            "learning": LearningWindow,
            "mgmt": ManagementConsole,
        }
        window = self.windows.get(key)
        if window is None or not window.winfo_exists():
            window = constructors[key](self.parent)
            self.windows[key] = window
            if self.learning is not None and hasattr(window, "set_learning"):
                window.set_learning(self.learning)
        else:
            window.deiconify()
            window.lift()
        return window

    def refresh(self, state, core):
        for key, window in tuple(self.windows.items()):
            if not window.winfo_exists():
                del self.windows[key]
            elif key == "activity":
                window.refresh(core)
            elif key == "fleet":
                window.refresh(state, core)
            elif key == "status":
                if hasattr(window, "set_learning"):
                    window.set_learning(self.learning)
                window.refresh(state, core)
            elif key == "learning":
                window.refresh(self.learning)
            elif key == "mgmt":
                if hasattr(window, "set_learning"):
                    window.set_learning(self.learning)
                window.refresh(state, core)
            else:
                window.refresh(core)
