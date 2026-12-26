from ..common import llm
from ..common.config import MAX_STEPS, SUMMARY_CAP
from ..common.tokens import OVERHEAD, clip
from ..common.trace import Trace
from ..task2_window.window import fit

PREFIX = "Conversation so far: "

class ContextManager:
    def __init__(self, system: str, trace: Trace, summarise: bool = True) -> None:
        self.system, self.trace, self.summarise = system, trace, summarise
        self.history: list[dict] = []
        self.memo = ""
        self.turns = self.evicted = 0

    def build(self, history: list[dict]) -> list[dict]:
        extra = SUMMARY_CAP + len(PREFIX) + OVERHEAD if self.summarise else 0
        messages, old = fit(self.system, history, extra)
        if old:
            self.evicted += len(old)
            self.trace.log("eviction", turn=self.turns, count=len(old),
                           first=old[0]["content"][:40])
            if self.summarise:
                self._update_memo(old)
        self.history = messages[1:]
        if self.memo:
            messages.insert(1, {"role": "system", "content": PREFIX + self.memo})
        return messages

    def _update_memo(self, old: list[dict]) -> None:
        for start in range(0, min(len(old), MAX_STEPS * 4), 4):  # small batches always fit
            lines = "\n".join(f"{m['role']}: {clip(m['content'], 1000)}" for m in old[start:start + 4])
            request = [{"role": "system", "content": llm.SUMMARY_PROMPT},
                       {"role": "user", "content": f"Memo: {self.memo}\n{lines}"}]
            try:
                self.memo = clip(llm.call(request, self.trace, "summary"), SUMMARY_CAP)
            except (llm.TransientError, llm.InvalidOutput) as e:
                self.trace.log("summary_failed", error=str(e), action="keep previous memo")

    def ask(self, text: str) -> str:
        if not text.strip():
            raise ValueError("Message is empty")
        if self.turns >= MAX_STEPS:
            self.trace.log("step_limit_reached", limit=MAX_STEPS)
            raise llm.BudgetError("Step limit reached")
        self.turns += 1
        messages = self.build(self.history + [{"role": "user", "content": text}])
        reply = llm.call(messages, self.trace)
        self.history.append({"role": "assistant", "content": reply})
        return reply
