from sim_core.battery import charge_rate


class ChargingManager:
    def __init__(self, core):
        self.core = core

    def tick_bot(self, bot):
        if not bot.charging:
            return False
        model = self.core.model["battery"]
        capacity = model["capacity_wh"]
        bot.battery_wh = min(capacity, bot.battery_wh + charge_rate(bot.battery_wh, capacity, model))
        bot.battery = int(100 * bot.battery_wh / capacity)
        if bot.battery >= 100:
            bot.charging = 0
            self.core.emit("charging_finished", actor=bot.bot_id, battery_pct=bot.battery)
        return True

    def manual_charge(self):
        model = self.core.model["battery"]
        # Demo-friendly: allow manual send from 35 % (model reserve is often 20 %)
        threshold = max(35, int(model.get("reserve_pct", 20)))
        candidates = [bot for bot in self.core.state.bots
                      if bot.battery <= threshold and not bot.busy
                      and not bot.charging and not bot.charge_approved
                      and not bot.failure_remaining]
        if not candidates:
            lowest = min((b.battery for b in self.core.state.bots), default=100)
            return (
                f"Kein Bot braucht Ladefreigabe (Schwelle ≤{threshold} %, "
                f"aktuell min. {lowest} %, und Bot muss frei sein)."
            )
        bot = min(candidates, key=lambda item: item.battery)
        bot.charge_requested = False
        bot.charge_approved = True
        state = self.core.state
        state.human_tasks += 1
        state.human_busy = max(state.human_busy, 2)
        state.fatigue = min(100, state.fatigue + 2)
        self.core.emit("manual_charge_requested", actor="EMP-1", bot=bot.bot_id)
        self.dispatch()
        return f"Mitarbeitende geben {bot.bot_id} manuell zur Ladestation frei."

    def request(self, bot):
        policy = self.core.state.policy
        autonomous = policy.ai_features["CHARGING"] and policy.autonomy >= 50
        first_request = not bot.charge_requested and not bot.charge_approved
        bot.charge_requested = True
        if first_request:
            self.core.emit("charge_waiting", actor=bot.bot_id, battery_pct=bot.battery)
        if autonomous:
            bot.charge_approved = True
        elif self.core.auto_humans and not self.core.state.human_busy:
            bot.charge_approved = True
            self.core.state.human_tasks += 1
            self.core.state.human_busy = 2
            self.core.state.fatigue = min(100, self.core.state.fatigue + 2)
            self.core.emit("manual_charge_requested", actor="EMP-1", bot=bot.bot_id, simulated=True)

    def dispatch(self):
        state = self.core.state
        limit = self.core.model["battery"]["chargers"]
        active = sum(bot.charging for bot in state.bots)
        queued = [bot for bot in state.bots if bot.charge_approved and not bot.busy and not bot.charging]
        queued.sort(key=lambda bot: (bot.battery, bot.bot_id))
        for bot in queued[:max(0, limit - active)]:
            bot.charge_requested = False
            bot.charge_approved = False
            bot.charging = 1
            self.core.emit("charging_started", actor=bot.bot_id, queue=len(queued), battery_pct=bot.battery)
