from ..common.trace import Trace
from ..common.tokens import budget
from .window import fit

def main() -> None:
    trace = Trace("task2_window", echo=True)
    history = [{"role": "user", "content": f"turn {i} " + "x" * 700} for i in range(20)]
    messages, evicted = fit("You are helpful.", history)
    trace.log("window", kept=len(messages) - 1, evicted=len(evicted), used=budget(messages),
              first_kept=messages[1]["content"][:7], system_kept=messages[0]["role"] == "system")
    trace.save()

if __name__ == "__main__":
    main()
