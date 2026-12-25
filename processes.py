from models import GameState, ProcessStep, Task
from systems import SYSTEMS
from warehouse import available_locations, find_bin, location_name


def _text(key: str, title: str, help_text: str, expected: str) -> ProcessStep:
    return ProcessStep(key, title, help_text, "text", expected)


def _number(key: str, title: str, help_text: str, expected, maximum=999, minimum=1):
    return ProcessStep(key, title, help_text, "number", expected, maximum=maximum, minimum=minimum)


def _confirm(key: str, title: str, help_text: str) -> ProcessStep:
    return ProcessStep(key, title, help_text, "confirm")


def _choice(key: str, title: str, help_text: str, options, expected=None):
    return ProcessStep(key, title, help_text, "select", expected, tuple(options))


def build_process(state: GameState, task: Task) -> list[ProcessStep]:
    source = find_bin(state, task.sku)
    scan = _text("sku", "Artikel scannen", f"Scanne den Artikelcode {task.sku}.", task.sku)

    if task.kind == "PICK":
        location = str(source["slot"]) if source else "missing"
        choices = [(location, location_name(source["slot"], state.system_key))] if source else [("missing", "Artikel nicht gefunden")]
        return [
            _confirm("tote", "Übergabe prüfen", f"Prüfe Behälter {task.reference} am Bot-Übergabepunkt."),
            _choice("location", "Quellplatz bestätigen", "Wähle den Lagerplatz des Artikels.", choices, location),
            scan,
            _number("qty", "Entnommene Menge bestätigen", f"Auftrag: {task.qty} Stück.", task.qty, task.qty),
            _confirm("port_pick", "Am Port kommissionieren",
                     "Entnimm die Ware aus dem bereitgestellten Bin und lege sie in den Auftragsbehälter."),
        ]

    if task.kind == "PUTAWAY":
        choices = available_locations(state, task.sku, task.qty) or [("full", "Kein Lagerplatz verfügbar")]
        return [
            _confirm("delivery", "Wareneingang übernehmen", f"Bestätige {task.qty} Stück aus dem Wareneingang."),
            scan,
            _number("qty", "Einlagermenge bestätigen", f"Es müssen {task.qty} Stück eingelagert werden.", task.qty, task.qty),
            _choice(
                "location", "Lagerplatz auswählen",
                f"Wähle einen kompatiblen Platz. Spielgrenze: "
                f"{SYSTEMS[state.system_key].bin_limit_g // 1000} kg / "
                f"{SYSTEMS[state.system_key].item_length_mm} mm je Bin.",
                choices,
            ),
        ]

    if task.kind == "RECEIVE":
        return [
            _text("reference", "Lieferschein prüfen", f"Gib Referenz {task.reference} ein.", task.reference),
            scan,
            _number("qty", "Liefermenge zählen", f"Erwartet werden {task.qty} Stück.", task.qty, task.qty),
            _confirm("damage", "Sichtprüfung bestätigen", "Bestätige, dass Ware und Verpackung geprüft wurden."),
        ]

    if task.kind == "QC":
        return [scan, _choice("result", "Prüfergebnis erfassen", "Ergebnis der Sicht- und Identitätsprüfung.", [
            ("pass", "In Ordnung – freigeben"), ("hold", "Abweichung – sperren"),
        ])]

    if task.kind == "PACK":
        return [
            _text("reference", "Auftrag scannen", f"Scanne Packauftrag {task.reference}.", task.reference),
            scan,
            _number("qty", "Packmenge abgleichen", f"Laut Auftrag {task.qty} Stück.", task.qty, task.qty),
            _choice("package", "Verpackung wählen", "Wähle eine geeignete Verpackung.", [
                ("small", "Karton S"), ("medium", "Karton M"), ("large", "Karton L"),
            ]),
        ]

    return _count_or_dispatch(state, task, source, scan)


def _count_or_dispatch(state, task, source, scan):
    if task.kind == "COUNT":
        location = str(source["slot"]) if source else "missing"
        choices = [(location, location_name(source["slot"], state.system_key))] if source else [("missing", "Kein Bestand gefunden")]
        return [
            _choice("location", "Lagerplatz auswählen", "Wähle den zu zählenden Platz.", choices, location),
            scan,
            _number("qty", "Istbestand zählen", "Trage die gezählte Menge ein (0 ist möglich).", None, 999, 0),
        ]
    return [
        _text("reference", "Sendung scannen", f"Scanne Packstück-ID {task.reference}.", task.reference),
        _confirm("address", "Versanddaten prüfen", "Adresse, Versandart und Etikett vergleichen."),
        _confirm("release", "Versand freigeben", "Bestätige die Übergabe an den Versanddienstleister."),
    ]
