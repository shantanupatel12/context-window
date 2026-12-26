from ..common.llm import BudgetError
from ..common.trace import Trace
from .accounting import require_fit

def main() -> None:
    trace = Trace("task1_accounting", echo=True)
    for size in (100, 3000, 9000):
        try:
            trace.log("accounting", **require_fit("You are helpful.", [{"role": "user", "content": "x" * size}]))
        except BudgetError as e:
            trace.log("budget_rejected", message=str(e))
    trace.save()

if __name__ == "__main__":
    main()
