from models import GameState, Task
from systems import SystemProfile

HUMAN_ROLE_LABELS = {
    "RECEIVE": "Wareneingang und Lieferscheine",
    "PICK": "Kommissionieren am Port",
    "QC": "Qualitätsprüfung",
    "PACK": "Verpacken und Etikettieren",
    "COUNT": "Inventur und Bestandskorrektur",
    "DISPATCH": "Versandprüfung und Freigabe",
    "PUTAWAY": "Einlagerung (manuelle Bedienung)",
}

ROBOT_ROLE_LABELS = {
    "TRANSPORT": "Behältertransport zum/vom Port",
    "PUTAWAY": "Einlagerung und Behälterbewegung",
    "RELOCATION": "Umlagerung blockierender Behälter",
    "PORT_PICK": "Greifarm-Picking am Port",
    "VISION_QC": "Kamera-Qualitätsprüfung",
    "CYCLE_COUNT": "Automatische Zyklus-Inventur",
    "PACK_ARM": "Greifarm-Unterstützung beim Packen",
    "RECEIVE_SCAN": "Automatisches Erfassen von Lieferungen",
    "DISPATCH_SCAN": "Automatische Versandkontrolle",
}

AI_FEATURE_LABELS = {
    "PRIORITY": "Aufträge priorisieren",
    "ASSIGNMENT": "Arbeit automatisch zuweisen",
    "SLOTTING": "Nachfrage-Slotting optimieren",
    "TRAFFIC": "Routen und Engpässe steuern",
    "CHARGING": "Laden der Botflotte planen",
}


def capable_actor(state: GameState, task: Task, profile: SystemProfile) -> str | None:
    policy = state.policy
    human = policy.human_roles
    robot = policy.robot_roles
    if task.kind == "PICK":
        if not robot["TRANSPORT"]:
            return None
        robot_can_pick = robot["PORT_PICK"] and profile.robotic_pick
        return _select_actor(state, human["PICK"], robot_can_pick)
    if task.kind == "PUTAWAY":
        robot_can_store = robot["TRANSPORT"] and robot["PUTAWAY"]
        return _select_actor(state, human["PUTAWAY"], robot_can_store)
    robot_capability = {
        "RECEIVE": "RECEIVE_SCAN",
        "QC": "VISION_QC",
        "PACK": "PACK_ARM",
        "COUNT": "CYCLE_COUNT",
        "DISPATCH": "DISPATCH_SCAN",
    }.get(task.kind)
    robot_can_process = bool(robot_capability and robot[robot_capability])
    if task.kind == "PACK":
        robot_can_process = robot_can_process and profile.robotic_pick
    return _select_actor(state, human.get(task.kind, False), robot_can_process)


def _select_actor(state: GameState, human_can: bool, robot_can: bool) -> str | None:
    ai_dispatches_robot = state.policy.autonomy >= 75 and state.policy.ai_features["ASSIGNMENT"]
    if robot_can and (not human_can or ai_dispatches_robot):
        return "robot"
    return "human" if human_can else None


def autonomy_mode(state: GameState) -> str:
    level = state.policy.autonomy
    if level < 25:
        return "Empfehlungen"
    if level < 75:
        return "Assistenz"
    return "Automatik"
