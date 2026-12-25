from __future__ import annotations

from dataclasses import dataclass, field
@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    demand: float
    color: str
    weight_g: int
    dimensions_mm: tuple[int, int, int]
    tote_type: str


@dataclass
class Bin:
    sku: str
    qty: int
    tote_type: str


@dataclass
class Bot:
    bot_id: str
    busy: int = 0
    energy: float = 0
    battery: int = 100
    battery_wh: float = 1000
    charging: int = 0
    route_lane: str | None = None
    charge_requested: bool = False
    charge_approved: bool = False
    location_slot: int | None = None
    destination_slot: int | None = None
    pending_relocation: dict | None = None
    failure_remaining: int = 0
    failure_count: int = 0


@dataclass
class Policy:
    human_roles: dict[str, bool] = field(default_factory=lambda: {
        "RECEIVE": True, "PICK": True, "QC": True, "PACK": True,
        "COUNT": True, "DISPATCH": True, "PUTAWAY": False,
    })
    robot_roles: dict[str, bool] = field(default_factory=lambda: {
        "TRANSPORT": True, "PUTAWAY": True, "RELOCATION": True,
        "PORT_PICK": False, "VISION_QC": False, "CYCLE_COUNT": False,
        "PACK_ARM": False, "RECEIVE_SCAN": False, "DISPATCH_SCAN": False,
    })
    ai_features: dict[str, bool] = field(default_factory=lambda: {
        "PRIORITY": True, "ASSIGNMENT": True, "SLOTTING": True,
        "TRAFFIC": True, "CHARGING": True,
    })
    autonomy: int = 0
    order_interval: int = 8
    shift_minutes: int = 3
    seed: int = 42


@dataclass
class Task:
    task_id: str
    kind: str
    sku: str
    qty: int
    priority: int
    reference: str
    assigned_actor: str | None = None
    assigned_resource: str | None = None
    assigned_by_ai: bool = False
    created_at_s: float = 0
    started_at_s: float | None = None
    service_s: float | None = None


@dataclass
class GameState:
    stacks: list[list[Bin]] = field(default_factory=lambda: [[] for _ in range(16)])
    bots: list[Bot] = field(default_factory=lambda: [Bot("BOT-1"), Bot("BOT-2")])
    system_key: str = "autostore"
    policy: Policy = field(default_factory=Policy)
    queue: list[Task] = field(default_factory=list)
    seconds: int = 180
    score: int = 0
    completed: int = 0
    missed: int = 0
    fatigue: int = 0
    quality: int = 100
    human_busy: int = 0
    traffic_jams: int = 0
    human_tasks: int = 0
    robot_tasks: int = 0
    ai_assignments: int = 0
    deadlocks_avoided: int = 0
    relocations: int = 0
    relocation_roi_seconds: float = 0
    relocation_cost_seconds: float = 0
    sim_time_s: float = 0
    slotting_cooldown: int = 0
    recommendation_cooldown: int = 0
    running: bool = False
    active_workflow: bool = False
    last_event: str = "Bereit für Schichtstart."
    # Process / queue errors with human-readable reasons (for UI)
    error_log: list = field(default_factory=list)


@dataclass(frozen=True)
class ProcessStep:
    key: str
    title: str
    help_text: str
    kind: str
    expected: object = None
    options: tuple[tuple[str, str], ...] = ()
    minimum: int = 1
    maximum: int = 999
