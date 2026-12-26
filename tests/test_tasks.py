import pytest
from src.common import llm
from src.common.config import MAX_CONTEXT, RESERVE
from src.common.tokens import budget
from src.common.trace import Trace
from src.task1_accounting.accounting import require_fit
from src.task2_window.window import fit
from src.task3_summary.manager import ContextManager
from src.task4_overflow.run import run
from src.task5_quality.run import evaluate

def msg(text): return {"role": "user", "content": text}

def test_accounting_success():
    r = require_fit("sys", [msg("hello")])
    assert r["used"] + r["reserve"] + r["free"] == MAX_CONTEXT

def test_accounting_over_budget():
    with pytest.raises(llm.BudgetError):
        require_fit("sys", [msg("x" * MAX_CONTEXT)])

def test_window_evicts_oldest_keeps_system():
    history = [msg(f"{i} " + "x" * 900) for i in range(20)]
    messages, evicted = fit("sys", history)
    assert messages[0]["role"] == "system"
    assert evicted == history[:len(evicted)] and messages[1:] == history[len(evicted):]
    assert budget(messages) + RESERVE <= MAX_CONTEXT

def test_window_oversized_latest_message():
    with pytest.raises(llm.BudgetError):
        fit("sys", [msg("x" * MAX_CONTEXT)])

def test_summary_keeps_evicted_fact():
    cm = ContextManager("sys", Trace("t"))
    cm.ask("My mentor is Priya.")
    for _ in range(20):
        cm.ask("filler " * 100)
    assert cm.evicted and "Priya" in cm.memo

def test_summary_failure_keeps_old_memo(monkeypatch):
    cm = ContextManager("sys", Trace("t"))
    cm.memo = "old memo"
    def down(*a, **k): raise llm.TransientError("down")
    monkeypatch.setattr(llm, "call", down)
    cm._update_memo([msg("x")])
    assert cm.memo == "old memo"

def test_overflow_200_turns():
    r = run(200)
    assert r["turns"] == 200 and r["context_length_errors"] == 0
    assert r["eviction_events"] > 0 and r["max_prompt_tokens"] + RESERVE <= MAX_CONTEXT

def test_overflow_without_manager_is_rejected():
    with pytest.raises(llm.ContextLengthError):
        llm.call([msg("text " * 50)] * 200, Trace("t"))

def test_quality_summary_beats_truncation():
    assert sum(evaluate(True)) == 5

def test_quality_truncation_forgets():
    assert sum(evaluate(False)) == 0

def test_retry_then_success():
    replies = iter([llm.TransientError("503"), "ok"])
    def flaky(m, n):
        r = next(replies)
        if isinstance(r, Exception): raise r
        return r
    trace = Trace("t")
    assert llm.call([msg("hi")], trace, transport=flaky, backoff=0) == "ok"
    assert trace.count("retry") == 1

def test_invalid_output_quarantined():
    trace = Trace("t")
    with pytest.raises(llm.InvalidOutput):
        llm.call([msg("hi")], trace, transport=lambda m, n: "")
    assert trace.count("quarantined") == 1
