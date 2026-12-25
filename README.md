# Swarm Lager – Python Edition

Die Python-Fassung ist eine eigenständige Desktop-App. Spiellogik und Oberfläche sind in Python
geschrieben und verwenden ausschließlich die Python-Standardbibliothek (Tkinter).

## Start

```sh
cd Swarm-Lager-Python
python3 main.py
```

### Rollen (Demo-Login)

| Benutzer | PIN  | Rolle          | Funktionen |
|----------|------|----------------|------------|
| `admin`  | 1234 | Administrator  | Policy, System, alle Leitstände, Lernen |
| `emp1`   | 1111 | Mitarbeitende  | Aufgaben abarbeiten, Wareneingang, Fehler melden |
| `op1`    | 2222 | Operator       | Flotte, Kennzahlen, Ablauf, Soll/Ist |

**SOLL/IST** vergleicht Mensch · Robotik · KI · Durchsatz · Lernen.  
**LERNEN** speichert Fehler (Bot-Ausfälle, Faults, manuelle Meldungen) und gibt Hinweise inkl. Autonomie-Anpassung.

### SQLite-Persistenz

Datei: `data/swarm_lager.db` (wird beim Start angelegt).

| Tabelle | Inhalt |
|---------|--------|
| `users` | Benutzer, Rollen, PIN (Demo) |
| `learning_events` | Fehler-/Störungsereignisse |
| `shift_runs` | Schichtauswertungen (JSON-Payload) |
| `audit_log` | Login, Logout, Fehler melden, Schichtende |

Beim Start: Nutzer und Lernhistorie werden geladen; neue Ereignisse und Schichten werden fortlaufend geschrieben.  
Tests: `python3 -m pytest tests/test_persistence.py -v`

**Performance:** WAL-Journal, `synchronous=NORMAL`, 8‑MiB-Cache, `temp_store=MEMORY`, Indizes auf Lern-/Audit-/Schicht-Abfragen, Batch-Insert `save_learning_events`, optional `store.optimize()` (ANALYZE + WAL-Checkpoint).

## Ablauf

Eine Auftragskarte öffnet einen mehrstufigen Arbeitsdialog. Scans, Mengen, Lagerplätze und
Prüfungen müssen bestätigt werden. Beim Kommissionieren fährt ein Bot den Bin zum Port; der
Mitarbeiter scannt die Ware und legt sie in den Auftragsbehälter. Nach dem Wareneingang wird
ein eigener Einlagerungsauftrag für einen Bot erzeugt.

Vor der Schicht können System, Zuständigkeiten und Schichtparameter über **„Rollen & KI“**
eingestellt werden. Das Fenster enthält getrennte Schalter für menschliche Aufgaben,
Roboterfähigkeiten und KI-Funktionen. Die Schichtdauer ist dort zwischen 1 und 10 Minuten
einstellbar; auch das Auftragsintervall lässt sich verändern.

Während einer Schicht öffnen die Schaltflächen oben vier unabhängige Leitstandfenster:

- **Ablauf:** zeitlich sortiertes Protokoll mit Simulationszeit, Ereignis, Auftrag und Ressource
  (zum Beispiel `EMP-1` oder `BOT-2`).
- **Flotte:** Akkustand, Standort, Ziel, Reparatur/Ladezustand sowie aktive Knoten- und
  Kantenreservierungen mit Start- und Endzeit.
- **Kennzahlen:** laufende Durchlaufzeit-, Auslastungs-, Energie- und Ausfallwerte samt
  Modellname, Seed und Evidenzstatus.
- **Soll / Ist:** konfigurierte Rollen, Fähigkeiten und KI-Autonomie im Vergleich zu
  Verfügbarkeit, Rückständen, Akku, Belastung und tatsächlich ausgeführten KI-Aktionen.

Der Simulationskern verarbeitet feste Zeitschritte aus dem Modell (Standard: 0,2 Sekunden).
Die Oberfläche plant ihre Ticks anhand dieses Kern-Zeitschritts, rechnet verstrichene Wandzeit
über `dt` auf und aktualisiert Ansichten nur bei einem neuen Simulationssekundenstand; die
3D-Szene wird nur bei geändertem Lager- oder Botzustand neu gezeichnet.

Die KI arbeitet lokal und regelbasiert, ohne externe API:

- **0–24 %:** Hinweise und Empfehlungen; der Mensch entscheidet und führt Prozesse aus.
- **25–45 %:** Zusätzlich Auftragspriorisierung und Empfehlungen zur Zuweisung.
- **50–55 %:** Bei aktivierter Funktion kommen Verkehrssteuerung und Ladeplanung hinzu.
- **60–70 %:** Zusätzliches Nachfrage-Slotting, sofern Umlagerung und Transport aktiviert sind.
- **75–100 %:** KI weist Aufgaben automatisch zu. Roboterfähigkeiten können Aufgaben
  vollständig übernehmen; menschliche Aufgaben bleiben als manuelle Prüfschritte in der Warteschlange.

Nach jedem Lauf werden Punkte, bearbeitete Aufträge, Fehler und KI-Zuweisungen angezeigt.
Der nächste Lauf wird mit dem vorherigen verglichen, damit sich andere Rollen und Autonomiestufen
spielerisch gegenüberstellen lassen. Eine manuelle Freigabe zur Ladestation steht bereit, wenn
die KI-Ladeplanung deaktiviert oder noch nicht autonom genug ist.

Vor der Schicht kann eines von vier vereinfachten Profilen gewählt werden:

Die Lagerhalle wird in der Mitte als laufend aktualisierte isometrische 3D-Ansicht gezeigt:
Behälter stehen entsprechend ihres Lagerplatzes und Stapels, Regale beziehungsweise Grid-Rails
werden je nach Profil gezeichnet, und Bots, Ports sowie Ladestation sind sichtbar.

- **AutoStore:** Cube-Grid, Bin-Umlagerungen und menschliche Portarbeit.
- **Ocado Smart Platform:** hochdichtes Grid; Greifarmhilfe bei standardisierten Picks, Personal bei Ausnahmen.
- **Exotec Skypod:** Regalgang-Modell mit Kletterrobotern (in der Beschreibung bis zu 14 m).
- **Hai Robotics HaiPick:** Regal-/Klettermodell mit standardisierten Behältern und modularer Skalierung.

Die Simulation erzwingt kompatible Behälterklassen je Schacht, systemabhängige Stapelhöhen und
Bin-Gewichts-/Formatgrenzen. Bots verbrauchen Akku und warten bei überlasteten Grid-Reihen oder
Regalgängen auf die Verkehrssteuerung. Autonomes Laden und KI-Routenwahl greifen nur dann ein,
wenn die entsprechende KI-Funktion und Autonomiestufe aktiviert sind.

## Simulationskern und Benchmarks

Die Oberfläche ist ein Adapter: Sie misst verstrichene Wandzeit und übergibt `dt` an den Tk-freien
Kern unter `sim_core/`. Der Kern führt feste Simulationsschritte von 0,2 Sekunden aus; ein Seed
steuert Auftragsmix, Referenzen, Servicezeiten, Ausfälle und Einsatzentscheidungen.

Bot-Fahrten verwenden je Systemprofil Beschleunigungs-/Bremsprofile, eine geschätzte Raster- oder
Regalgeometrie und optionale Hubwege. Eine Zeitfenster-Reservierung plant Knoten und Kanten mit
Kapazitätsgrenzen; Konflikte verschieben nachfolgende Fahrten statt Bots gleichzeitig durch dieselbe
Ressource fahren zu lassen. Energie hängt von Strecke, Nutzlast und Hub ab. Ladeleistung wird oberhalb
der CV-Schwelle reduziert; Stationen besitzen eine begrenzte Kapazität und eine priorisierte Warteschlange.
Ausfälle werden je Fahrt mit einer MTBF-basierten Wahrscheinlichkeit gezogen; die Reparaturzeit folgt
einer Dreiecksverteilung und verlängert die geplante Belegung.

Headless Benchmark-Läufe starten ohne UI:

```sh
python3 benchmark.py --runs 20 --seed 42 --autonomy 75 --output runs/benchmark.jsonl
```

Gepaarte A/B-Läufe mit identischen Seeds und 95%-Konfidenzintervallen:

```sh
python3 benchmark.py --runs 20 --seed 42 --autonomy 35 --compare-autonomy 80
```

Weitere Optionen zeigt `python3 benchmark.py --help`. Das JSONL-Protokoll enthält Ereignisse und
Kennzahlen wie Aufträge/Minute, P95-Auftragsdurchlaufzeit, Mitarbeiter-/Flottenauslastung,
Umlagerungen, Ausfälle, Reparaturzeit und geschätzte Energie pro Auftrag. Modellwerte stehen in
`profiles/base.json`; deren Evidenzstatus ist explizit `estimated`. Umlagerungen erfolgen nur, wenn
der prognostizierte Zeitnutzen die angesetzten Zeit- und Energiekosten übersteigt.

### Standortdaten zur Teilkalibrierung

Es wurden keine realen Betriebslogs mitgeliefert. Für eine Teilkalibrierung akzeptiert
`calibrate.py` eine CSV mit den Spalten:

```text
activity,actor,task_kind,start_time,end_time,system,distance_m,energy_wh,battery_start_pct,battery_end_pct
```

`start_time`/`end_time` dürfen Sekundenwerte oder ISO-8601-Zeitstempel sein. `activity` kann
`service` (Akteur `human`/`robot` plus Task), `travel` (Systemschlüssel plus Strecke), `energy`
(Wh plus Strecke), `repair` oder `charging` (Akku-Prozent vorher/nachher) sein. Für jede
Parametergruppe sind mindestens drei Beobachtungen erforderlich. Beispiel:

```sh
python3 calibrate.py --input standort.csv --output profiles/standort.json
python3 benchmark.py --model profiles/standort.json --runs 20 --autonomy 35 --compare-autonomy 80
```

Das Programm verlangt einen noch freien Ausgabepfad und überschreibt weder vorhandene Modelle noch
`base.json`. Nicht
beobachtete Parameter – darunter Beschleunigung, MTBF und der genaue Verlauf der Ladekurve –
bleiben als Schätzwerte markiert. Das Modell erhält dann den Status `partially_calibrated`.
Zur vollständigen Validierung müssen die eigenen Zeitstempel, Strecken, Energie- und Störungslogs
mit Simulationsdurchläufen desselben Standorts verglichen werden.

**Validierungsgrenze:** Das ist ein reproduzierbarer Simulationskern mit geschätzten Startwerten,
noch kein kalibrierter Digital Twin. Verkehrsreservierungen, Kinematik, Akku, Laden und
MTBF-/MTTR-Ausfälle sind vereinfachte Modelle ohne echte OEM- oder Standortdaten. Thermik,
Alterung, automatische Ausweichrouten/Parking Bays und belastbare Deadlock-/Livelock-Erkennung
sind noch nicht modelliert.
Die Systemprofile sind Trainings-Abstraktionen, keine exakten Herstellerkonfigurationen.
Das Raster, Bot-Anzahlen, Gewichte und Verkehrsparameter sind Spielwerte; reale Installationen
haben je nach Standort andere Layouts, Regeln und Leistungsdaten. Die Verkehrsqueue illustriert
Konflikte auf gemeinsam genutzten Routen, ist aber kein vollständiger Deadlock- oder Flottenplaner.

## Hardware-Adapter (Digital Twin / HIL)

Die Simulation bleibt die einzige Wahrheit. `sim_core/hardware_adapter.py` definiert:

- **Protokoll:** `MOVE_TO`, `LIFT_BIN`, `DROP_BIN`, `PORT_SIGNAL`, `SET_LED` → Hardware  
  und `ACK`, `POS_REACHED`, `BIN_DETECTED`, `STALL_ERROR`, `BATTERY_MV` ← Hardware
- **`MockHardwareAdapter`:** reines Simulations-Mock (sofort oder verzögert ACK/POS_REACHED)
- **Anbindung:** optional an `SimulationCore(..., hardware=adapter)` – bei Bot-Fahrten wird `MOVE_TO` gesendet, Telemetrie landet im Event-Bus als `hw_telemetry`

Später kann derselbe Adapter durch Serial/MQTT ersetzt werden, ohne die Kernlogik zu ändern.

```python
from sim_core.hardware_adapter import MockHardwareAdapter
from sim_core.core import SimulationCore

mock = MockHardwareAdapter(delay_s=0.2)  # 0 = instant
core = SimulationCore(state, hardware=mock)
```

Tests: `python3 -m pytest tests/test_hardware_adapter.py -v`

## Fault-Injection (Show-Effekt & Robustheit)

`sim_core/fault_injection.py` – Strategien für Demos und spätere HIL-Tests:

| Kind | Wirkung |
|------|---------|
| `STALL` | Bot blockiert (failure_remaining + busy), neue Routen abgelehnt |
| `LOW_BATTERY` | Akku auf Reserve → Ladeanforderung |
| `COMM_LOSS` | Keine neuen MOVE-Befehle; Adapter sendet `STALL_ERROR` |
| `PORT_BLOCKED` | Port als belegt markiert |
| `TRAFFIC_JAM` | Extra-Wartezeit auf nächste Reservation |
| `LIFT_JAM` | Vertikalachse gestört (wie STALL) |
| `RANDOM_MTBF` | Sofort eine stochastische MTBF-Störung |

```python
core.inject_fault("STALL", bot_id="BOT-1", duration_s=25)
core.inject_fault("TRAFFIC_JAM", duration_s=40, extra_wait_s=12)
core.clear_faults(kind="STALL")
```

Events: `fault_injected`, `fault_cleared`, `route_rejected`.  
Tests: `python3 -m pytest tests/test_fault_injection.py -v`

## MTBF / MTTR-Statistiken (vertieft)

Generatives Modell: `P(fail) = 1 - exp(-mission_s / MTBF)`.  
Schätzer: **MLE** über Expositionszeit (Summe aller Missionsdauern, auch bei Überleben).

| Kennzahl | Bedeutung |
|----------|-----------|
| `observed_mtbf_hours` | `exposure_s / failures / 3600` (ohne Ausfall: zensierte Untergrenze) |
| `observed_mtbf_ci95_*` | 95 %-KI (χ², Wilson–Hilferty; ohne Ausfall nur Untergrenze) |
| `lambda_per_hour` | Ausfallrate λ̂ = failures / exposure_h |
| `mean_tbf_s` | Mittel der Zeiten zwischen Flotten-Ausfällen |
| `observed_mttr_s` | Mittel der Reparaturzeiten |
| `availability` | empirisch: Betrieb / (Betrieb + Ausfall) |
| `availability_model` | MTBF / (MTBF + MTTR) |
| `exposure_s` | kumulierte Missionszeit (alle Bots) |
| `censored` | `true`, wenn noch kein Ausfall trotz Exposition |
| `per_bot_failures` | Failures, Exposure, MTBF je Bot |

Tests: `python3 -m pytest tests/test_reliability_stats.py -v`

Die Module sind klein gehalten; kein Python-Skript überschreitet 150 Zeilen.

## Phase 0-Abschluss

Validierung: `python3 -m pytest -q` – 59 Tests bestanden, auch in umgekehrter Testreihenfolge.
Die lokale `pytest.ini` verhindert, dass Konfigurationen aus übergeordneten Projekten übernommen werden.

## Autor & Lizenz

Autor: Thomas Heddes / heddes-python-dev

Lizenz: MIT (siehe [LICENSE](./LICENSE)).
