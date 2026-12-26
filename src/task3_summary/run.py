from ..common.trace import Trace
from .manager import ContextManager

def main() -> None:
    trace = Trace("task3_summary")
    cm = ContextManager("You are helpful.", trace)
    cm.ask("My project code is ORION-42.")
    for i in range(20):
        cm.ask(f"Note {i}: " + "background detail " * 30)
    print("Evicted messages:", cm.evicted)
    print("Memo:", cm.memo)
    print("Trace:", trace.save())

if __name__ == "__main__":
    main()
