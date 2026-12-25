from policy import capable_actor
from robots import available_bot
from systems import SYSTEMS
from warehouse import preview_rebalance


class PolicyDispatcher:
    def __init__(self, core):
        self.core = core

    def arrive_orders(self):
        core = self.core
        while core.sim_time_s + 1e-9 >= core.next_order_s:
            chance = core.model["arrivals"]["receive_probability"]
            core.add_task("RECEIVE" if core.order_rng.random() < chance else None, origin="scheduled")
            core.next_order_s += core.state.policy.order_interval

    def run_policy(self):
        state = self.core.state
        policy = state.policy
        if policy.ai_features["PRIORITY"] and policy.autonomy >= 25:
            state.queue.sort(key=lambda task: (-task.priority, task.task_id))
        self._run_slotting()
        if state.active_workflow:
            return
        if self.core.auto_humans or (policy.autonomy >= 75 and policy.ai_features["ASSIGNMENT"]):
            self._assign_next()
        elif policy.autonomy >= 25 and policy.ai_features["ASSIGNMENT"] and state.queue:
            if state.recommendation_cooldown == 0:
                task = state.queue[0]
                actor = capable_actor(state, task, SYSTEMS[state.system_key])
                state.last_event = f"KI empfiehlt {actor or 'keine'}-Zuweisung: {task.kind}."
                self.core._emit("ai_recommendation", task_id=task.task_id, actor=actor)
                state.recommendation_cooldown = 10

    def _assign_next(self):
        core = self.core
        state = core.state
        for task in state.queue:
            if task.assigned_by_ai and not core.auto_humans:
                continue
            actor = task.assigned_actor or capable_actor(state, task, SYSTEMS[state.system_key])
            if actor is None or (actor == "human" and state.human_busy):
                continue
            if actor == "robot" and not available_bot(state, core.model["battery"]["reserve_pct"]):
                continue
            if task.kind == "PICK" and not available_bot(state, core.model["battery"]["reserve_pct"]):
                continue
            if actor == "human" and not core.auto_humans:
                task.assigned_actor = actor
                task.assigned_resource = "EMP-1"
                task.assigned_by_ai = True
                state.last_event = f"KI weist {task.kind} dem Menschen zu; Prüfschritte bleiben manuell."
                core._emit("task_assigned", task_id=task.task_id, actor=actor,
                           resource=task.assigned_resource, by_ai=True)
                return
            ai_assigned = (state.policy.autonomy >= 75
                           and state.policy.ai_features["ASSIGNMENT"])
            if core.work.start(task, actor, ai_assigned):
                state.last_event = f"{task.kind} für {actor} eingeplant."
                core._emit("task_assigned", task_id=task.task_id, actor=actor,
                           resource=task.assigned_resource, by_ai=ai_assigned)
                return

    def _run_slotting(self):
        core = self.core
        state = core.state
        if (state.policy.autonomy < 60 or not state.policy.ai_features["SLOTTING"]
                or not state.policy.robot_roles["RELOCATION"]
                or not state.policy.robot_roles["TRANSPORT"] or not available_bot(state)
                or state.slotting_cooldown):
            return
        candidate = preview_rebalance(state, core.model)
        state.slotting_cooldown = 30
        if candidate is None:
            return
        if any(bot.pending_relocation and bot.pending_relocation["slot"] == candidate["slot"]
               for bot in state.bots):
            return
        route = core.fleet.relocate(candidate)
        slot = candidate["slot"]
        state.last_event = f"KI führt ROI-Umlagerung aus. {route}"
        core._emit("relocation", slot=slot, route=route,
                   net_savings_s=round(candidate["net_savings_s"], 2))
