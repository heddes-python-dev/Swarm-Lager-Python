# Swarm Lager – Modul- und Projektkarte

Ziel: **Dateien ≤ 150 Zeilen**, **Schnittstellen (Ports)** zwischen Paketen, **zubuchbare** Funktionen.

## Projekte / Pakete

| Paket | Zuständig für | Nicht zuständig für |
|-------|----------------|---------------------|
| **contracts** | Öffentliche Interfaces (`Protocol`) | Implementierung |
| **packages/kernel** | Gemeinsame Modelle, Events, Registry | UI, DB-Details |
| **packages/wms** | Artikel, Orte, Bestand, Buchungen | Robotik-Simulation |
| **packages/sim** | Zeit, Bots, Traffic, Faults, Metrics | Artikelstamm-UI |
| **packages/ai** | Policy, Autonomie, Lernphasen | Persistenz-Schema |
| **packages/desktop** | Tkinter-Fenster (dünn) | Fachlogik |
| **apps / app.py** | Composition Root – verdrahtet Ports | Domänenlogik |

## Optional zubuchbar

| Plugin | Port | Wann weglassen |
|--------|------|----------------|
| WMS | `InventoryPort` | Nur Simulations-Demo |
| Simulation | `SimulationPort` | Reines WMS ohne Bots |
| AI / Learning | `LearningPort` | Statische Regeln |
| Hardware HIL | `HardwarePort` | Kein physisches Modell |
| Desktop UI | — | Headless / API-only |
| Persistenz | `AuditPort`, `RunStorePort` | In-Memory-Tests |

## Abhängungsregel

```
desktop → contracts + (wms | sim | ai) über Ports
wms     → contracts, kernel  (kein sim_core)
sim     → contracts, kernel  (kein wms_window)
ai      → contracts, kernel
app     → alles verdrahten, keine Fachlogik
```

**Verboten:** `ui` importiert `sim_core.fleet` direkt; `wms` importiert `warehouse_scene`.

## Datei-Limit

- Neue Datei: **max. 150 Zeilen** (ohne leere Schlusszeile).
- Darüber: splitten (`_paint_*`, Tabs, Store vs. Service).
- Öffentliche API eines Moduls steht in `__init__.py` oder in `contracts/`.

## Review-Befund (Ist)

| Datei | Zeilen | Maßnahme |
|-------|--------|----------|
| app.py | ~380 | Composition dünn halten, Dialoge auslagern |
| wms_window.py | ~374 | Tabs in `wms/ui/*` |
| management_console.py | ~369 | Painter pro Tab |
| warehouse_scene.py | ~331 | draw_bins / draw_bots / hud |
| persistence.py | ~286 | schema + users + learning stores |
| learning.py | ~279 | phases vs. hints |
| wms_store.py | ~269 | articles/locations/stock files |
| hardware_adapter.py | ~246 | protocol models vs. mock |
| reliability.py | ~213 | stats helpers split |

## Nächster Umbau-Schritt

1. `contracts` stabil halten  
2. WMS-UI splitten  
3. Scene splitten  
4. `app.py` nur noch Registry + Start  
