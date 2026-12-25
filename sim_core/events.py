import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class SimEvent:
    time_s: float
    kind: str
    data: dict


class EventBus:
    def __init__(self, retain_history: bool = True):
        self.listeners = []
        self.history = []
        self.retain_history = retain_history

    def subscribe(self, listener):
        self.listeners.append(listener)

    def publish(self, time_s: float, kind: str, **data):
        event = SimEvent(round(time_s, 3), kind, data)
        if self.retain_history:
            self.history.append(event)
        for listener in tuple(self.listeners):
            listener(event)


class JsonlWriter:
    def __init__(self, path: str | Path):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        self.file = target.open("w", encoding="utf-8")

    def __call__(self, event: SimEvent):
        self.file.write(json.dumps(asdict(event), ensure_ascii=False, sort_keys=True) + "\n")
        self.file.flush()

    def close(self):
        self.file.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
