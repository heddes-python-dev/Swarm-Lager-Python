from dataclasses import dataclass


@dataclass(frozen=True)
class SystemProfile:
    key: str
    name: str
    architecture: str
    description: str
    bots: int
    ports: int
    stack_height: int
    bin_limit_g: int
    item_length_mm: int
    aisle_capacity: int
    robotic_pick: bool = False


SYSTEMS = {
    "autostore": SystemProfile(
        key="autostore", name="AutoStore", architecture="Cube-Grid",
        description="Cube-Storage: Grid-Roboter heben Behälter; blockierende Bins werden umgelagert. Menschen kommissionieren an Ports.",
        bots=3, ports=1, stack_height=3, bin_limit_g=15000, item_length_mm=320,
        aisle_capacity=1,
    ),
    "ocado": SystemProfile(
        key="ocado", name="Ocado Smart Platform", architecture="Hochdichtes Grid",
        description="Großes Grid mit sehr hoher Bot-Dichte. On-Grid-Greifarme helfen bei standardisierten Picks; Personal behandelt schwierige Griffe und Ausnahmen.",
        bots=5, ports=2, stack_height=4, bin_limit_g=18000, item_length_mm=350,
        aisle_capacity=2, robotic_pick=True,
    ),
    "exotec": SystemProfile(
        key="exotec", name="Exotec Skypod", architecture="Regalgänge · Kletterroboter",
        description="Bodenfahrende Roboter klettern in Regalen – laut Systembeschreibung bis zu 14 m. Gemeinsame Gänge sind Engpässe.",
        bots=3, ports=1, stack_height=4, bin_limit_g=15000, item_length_mm=320,
        aisle_capacity=1,
    ),
    "hai": SystemProfile(
        key="hai", name="Hai Robotics HaiPick", architecture="Regalgänge · Kletterroboter",
        description="Kletter- und Behälterroboter für hohe, dichte Regale; modular skalierbar. Standardbehälter und freie Gänge sind Voraussetzung.",
        bots=3, ports=2, stack_height=4, bin_limit_g=18000, item_length_mm=350,
        aisle_capacity=2,
    ),
}

PROFILE_NOTE = "Vereinfachte Spielprofile – keine Herstellerkonfiguration oder exakte Leistungsdaten."
