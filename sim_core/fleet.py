import math

from sim_core.battery import consume
from sim_core.charging import ChargingManager
from sim_core.hardware_adapter import make_move_command
from sim_core.reliability import maybe_fail
from sim_core.traffic import ReservationTable
from robots import available_bot
from systems import SYSTEMS
from warehouse import apply_rebalance


class FleetManager:
    def __init__(self, core):
        self.core = core
        self.table = ReservationTable()
        self.charger = ChargingManager(core)
        capacity = core.model["battery"]["capacity_wh"]
        for bot in core.state.bots:
            bot.battery_wh = capacity * bot.battery / 100

    def plan(self, bot, origin, target, start_s, level=0):
        state = self.core.state
        profile = SYSTEMS[state.system_key]
        architecture = "grid" if profile.architecture in {"Cube-Grid", "Hochdichtes Grid"} else "rack_climber"
        motion = dict(self.core.model["motion"][architecture])
        motion["ports"] = profile.ports
        vertical = max(0, level) * motion["height_per_level_m"]
        plan = self.table.plan(
            bot.bot_id, origin, target, start_s, motion, profile.aisle_capacity, vertical,
        )
        return plan

    def start_route(self, bot, plans, destination, service_s=0.0, payload_kg=0.0):
        # Fault gate: blocked bots do not accept new motion
        if getattr(self.core, "faults", None) and self.core.faults.is_blocked(bot.bot_id):
            self.core.emit("route_rejected", actor=bot.bot_id, reason="active_fault")
            return 0.0, 0.0
        start = self.core.sim_time_s
        # Optional traffic-jam penalty from fault injection
        penalty = 0.0
        if getattr(self.core, "faults", None):
            penalty = self.core.faults.traffic_penalty_s()
        finish = plans[-1].arrival_s + service_s + penalty
        bot.busy = max(1, math.ceil(finish - start))
        bot.destination_slot = destination
        bot.route_lane = _lane_name(self.core.state.system_key, destination)
        battery_model = self.core.model["battery"]
        capacity = battery_model["capacity_wh"]
        energy = sum(
            (plan.distance_m - plan.vertical_m)
            * (battery_model["drive_wh_per_m"] + payload_kg * battery_model["payload_wh_per_m_per_kg"])
            + plan.vertical_m * battery_model["lift_wh_per_m"] for plan in plans
        )
        consume(bot, energy, capacity)
        repair_s = maybe_fail(self.core, bot, finish - start)
        for plan in plans:
            self.core.emit("bot_dispatched", actor=bot.bot_id, route=list(plan.path),
                           start_s=round(plan.start_s, 2), arrival_s=round(plan.arrival_s, 2))
            self.core.emit(
                "traffic_reservation", actor=bot.bot_id, path=list(plan.path),
                start_s=round(plan.start_s, 2), arrival_s=round(plan.arrival_s, 2),
                wait_s=round(plan.wait_s + penalty, 2), distance_m=round(plan.distance_m, 2),
            )
            if plan.wait_s or penalty:
                self.core.state.traffic_jams += 1
                self.core.state.deadlocks_avoided += 1
        # Hardware bridge: emit MOVE_TO so Mock/HIL can follow the same path
        if getattr(self.core, "hardware", None) is not None:
            cmd = make_move_command(bot.bot_id, destination)
            self.core.hardware.send(cmd)
            payload = cmd.to_dict()
            payload.pop("kind", None)
            self.core.emit("hw_command", hw_kind=cmd.kind, **payload)
        return finish - start, repair_s

    def tick(self):
        state = self.core.state
        model = self.core.model["battery"]
        for bot in state.bots:
            self.core.failure_seconds += int(bot.failure_remaining > 0)
            if bot.failure_remaining:
                bot.failure_remaining -= 1
                if not bot.failure_remaining:
                    self.core.emit("bot_repaired", actor=bot.bot_id, failures=bot.failure_count)
            if self.charger.tick_bot(bot):
                continue
            if bot.busy:
                bot.busy -= 1
                if bot.busy == 0:
                    bot.location_slot = bot.destination_slot
                    self.core.emit(
                        "bot_arrived", actor=bot.bot_id,
                        location="Port" if bot.location_slot is None else f"Platz {bot.location_slot}",
                    )
                    bot.destination_slot = None
                    bot.route_lane = None
                    if bot.pending_relocation:
                        candidate = bot.pending_relocation
                        bot.pending_relocation = None
                        if apply_rebalance(state, candidate):
                            state.score += 25
                            self.core.emit(
                                "relocation_completed", actor=bot.bot_id, slot=candidate["slot"],
                                net_savings_s=round(candidate["net_savings_s"], 2),
                            )
                        else:
                            self.core.emit("relocation_cancelled", actor=bot.bot_id, slot=candidate["slot"])
            elif bot.battery <= model["reserve_pct"]:
                self.charger.request(bot)
        self.charger.dispatch()

    def manual_charge(self):
        return self.charger.manual_charge()

    def relocate(self, candidate):
        slot = candidate["slot"]
        bot = available_bot(
            self.core.state, self.core.model["battery"]["reserve_pct"],
        )
        if bot is None:
            return "Umlagerung nicht möglich: kein Bot verfügbar."
        if any(item.pending_relocation and item.pending_relocation["slot"] == slot
               for item in self.core.state.bots):
            return "Für diesen Lagerplatz ist bereits eine Umlagerung geplant."
        plan = self.plan(bot, bot.location_slot, slot, self.core.sim_time_s)
        _, repair_s = self.start_route(bot, [plan], slot, payload_kg=5.0)
        bot.pending_relocation = candidate
        self.core.emit("relocation_started", actor=bot.bot_id, slot=slot,
                       arrival_s=round(plan.arrival_s + repair_s, 2))
        return f"{bot.bot_id} fährt zur Umlagerung nach Lagerplatz {slot}."

def _lane_name(system_key, slot):
    if slot is None:
        return "Port"
    profile = SYSTEMS[system_key]
    lane = slot // 4 + 1 if profile.architecture in {"Cube-Grid", "Hochdichtes Grid"} else slot % 4 + 1
    return f"Grid-Reihe {lane}" if "Grid" in profile.architecture else f"Regalgang {lane}"
