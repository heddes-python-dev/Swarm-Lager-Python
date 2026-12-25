"""Monitor and WMS window openers."""

from __future__ import annotations

from wms_window import WmsWindow


class ViewsMixin:
    def _show_monitor(self, key):
        self.monitors.show(key)
        self.refresh()

    def show_activity(self):
        if self._deny("view_activity"):
            return
        self._show_monitor("activity")

    def show_fleet(self):
        if self._deny("view_fleet"):
            return
        self._show_monitor("fleet")

    def show_metrics(self):
        if self._deny("view_metrics"):
            return
        self._show_monitor("metrics")

    def show_management(self):
        if not (self.session.can("view_metrics") or self.session.can("view_soll_ist")
                or self.session.can("admin_panel")):
            self._deny("view_metrics")
            return
        self._show_monitor("mgmt")

    def show_learning(self):
        if self._deny("view_learning") and not self.session.can("view_soll_ist"):
            if not self.session.user:
                self._deny("view_learning")
                return
        self._show_monitor("learning")

    def show_wms(self):
        if not self.ctx.has("wms") or self.wms is None:
            return
        if not self.session.user:
            self._deny("work_task")
            return
        if self.wms_window is None or not self.wms_window.winfo_exists():
            uid = self.session.user.user_id
            self.wms_window = WmsWindow(self.root, self.wms, user_id=uid)
        else:
            self.wms_window.deiconify()
            self.wms_window.lift()
        self.wms_window.refresh()
        self.store.audit("open_wms", self.session.user.user_id)

