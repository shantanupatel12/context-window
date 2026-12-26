# Context Window Manager (Topic 2)
Keeps a conversation under a hard token ceiling with accounting, a sliding window and rolling summaries.

## Setup (Python 3.10+)
    python -m venv .venv
    .venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt

## Run
    python -m pytest -v
    python -m src.task1_accounting.run
    python -m src.task2_window.run
    python -m src.task3_summary.run
    python -m src.task4_overflow.run
    python -m src.task5_quality.run
    python -m src.guardrails.run
    python -m src.guardrails.secrets_check

## Real model (optional, any OpenAI-compatible provider)
Without a key, a rule-based stand-in is used (not an LLM). PowerShell:

    $env:LLM_API_KEY="your-key"
    $env:LLM_BASE_URL="https://api.groq.com/openai/v1"
    $env:LLM_MODEL="a-model-name-from-your-provider"

For a short real overflow run: `python -m src.task4_overflow.run --turns 30`
(the full 200 turns makes many calls and may hit rate limits).

## Reflection
The manager computes the budget before every call: the system prompt, any memo, the history and a
reserve for the reply must fit inside 8000 tokens. Instead of a model-specific tokenizer it counts
UTF-8 bytes, which is a safe upper bound for byte-level tokenizers. The cost is that real capacity is
wasted, often more than half for English text, so a provider tokenizer would be the first improvement.

The sliding window keeps the newest unbroken run of messages. The starter snippet continued past a
message that did not fit, which could keep older turns while dropping newer ones and leave gaps in
the conversation. Stopping at the first misfit avoids this. The system message is never a candidate
for eviction, and a request that cannot fit at all is refused.

Rolling summaries fold evicted turns into a memo in batches of four, so the summary call itself
cannot overflow. Space for the memo is reserved before eviction, and the memo is clipped to its cap.
If summarising fails, the previous memo is kept, which means the turns evicted in that batch are lost.

In offline mode, truncation recalls none of the five planted facts and summarisation recalls all
five. This proves the plumbing, not model quality: the stand-in only extracts sentences shaped like
"my X is Y". A real model is needed to measure how much a summary actually preserves, including
facts phrased in unexpected ways, and the added latency and cost of summary calls.

Limitations: in-memory history, no parallel conversations, and clipping can cut a memo mid-sentence.


## Test output
```
============================= test session starts =============================
platform win32 -- Python 3.15.2, pytest-8.3.5, pluggy-1.7.0 -- C:\Users\shant\Downloads\context-window\context-window\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\shant\Downloads\context-window\context-window
configfile: pytest.ini
plugins: anyio-4.16.0
collecting ... collected 12 items

tests/test_tasks.py::test_accounting_success PASSED                      [  8%]
tests/test_tasks.py::test_accounting_over_budget PASSED                  [ 16%]
tests/test_tasks.py::test_window_evicts_oldest_keeps_system PASSED       [ 25%]
tests/test_tasks.py::test_window_oversized_latest_message PASSED         [ 33%]
tests/test_tasks.py::test_summary_keeps_evicted_fact PASSED              [ 41%]
tests/test_tasks.py::test_summary_failure_keeps_old_memo PASSED          [ 50%]
tests/test_tasks.py::test_overflow_200_turns PASSED                      [ 58%]
tests/test_tasks.py::test_overflow_without_manager_is_rejected PASSED    [ 66%]
tests/test_tasks.py::test_quality_summary_beats_truncation PASSED        [ 75%]
tests/test_tasks.py::test_quality_truncation_forgets PASSED              [ 83%]
tests/test_tasks.py::test_retry_then_success PASSED                      [ 91%]
tests/test_tasks.py::test_invalid_output_quarantined PASSED              [100%]

============================= 12 passed in 0.22s ==============================
```
