import json, time
from pathlib import Path

class Trace:
    def __init__(self, name: str, echo: bool = False) -> None:
        self.name, self.echo, self.events = name, echo, []

    def log(self, event: str, **data) -> None:
        row = {"ts": round(time.time(), 3), "event": event, **data}
        self.events.append(row)
        if self.echo:
            print(json.dumps(row))

    def count(self, event: str) -> int:
        return sum(e["event"] == event for e in self.events)

    def save(self) -> Path:
        path = Path("traces") / f"{self.name}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(self.events, indent=1), encoding="utf-8")
        return path
