from ..common.config import MAX_CONTEXT, RESERVE
from ..common.llm import BudgetError
from ..common.tokens import budget

def fit(system: str, history: list[dict], extra: int = 0) -> tuple[list[dict], list[dict]]:
    """Keep the newest unbroken run of turns. Returns (messages, evicted oldest-first).
    `extra` holds space for the summary memo. The system message is never evicted."""
    head = [{"role": "system", "content": system}]
    free = MAX_CONTEXT - RESERVE - extra - budget(head)
    if free < 0 or (history and budget(history[-1:]) > free):
        raise BudgetError("System prompt plus latest message cannot fit")
    start = len(history)
    while start and budget([history[start - 1]]) <= free:
        start -= 1
        free -= budget([history[start]])
    return head + history[start:], history[:start]
