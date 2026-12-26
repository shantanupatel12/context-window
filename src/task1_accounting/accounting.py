from ..common.config import MAX_CONTEXT, RESERVE
from ..common.llm import BudgetError
from ..common.tokens import budget

def account(system: str, history: list[dict]) -> dict:
    used = budget([{"role": "system", "content": system}] + history)
    return {"used": used, "reserve": RESERVE, "free": MAX_CONTEXT - used - RESERVE,
            "limit": MAX_CONTEXT}

def require_fit(system: str, history: list[dict]) -> dict:
    report = account(system, history)
    if report["free"] < 0:
        raise BudgetError(f"Request is {-report['free']} tokens over budget")
    return report
