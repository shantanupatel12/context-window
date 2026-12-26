import argparse
from ..common import llm
from ..common.config import MAX_STEPS
from ..common.trace import Trace
from ..task3_summary.manager import ContextManager

def run(turns: int = 200, name: str = "task4_overflow") -> dict:
    trace = Trace(name)
    cm = ContextManager("You are helpful.", trace)
    errors = failures = 0
    for i in range(min(turns, MAX_STEPS)):
        try:
            cm.ask(f"Turn {i}: " + "some conversation text " * 12)
        except llm.ContextLengthError:
            errors += 1
        except (llm.TransientError, llm.InvalidOutput):
            failures += 1
    used = [e["used"] for e in trace.events if e["event"] == "model_call"]
    result = {"turns": cm.turns, "context_length_errors": errors, "other_failures": failures,
              "evicted_messages": cm.evicted, "eviction_events": trace.count("eviction"),
              "max_prompt_tokens": max(used, default=0), "model_calls": len(used),
              "mode": "real" if llm.is_real() else "offline"}
    trace.log("result", **result)
    trace.save()
    return result

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--turns", type=int, default=200)
    result = run(parser.parse_args().turns)
    for key, value in result.items():
        print(f"{key:24}{value}")
    print("Eviction log: traces/task4_overflow.json")

if __name__ == "__main__":
    main()
