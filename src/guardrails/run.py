"""Makes every guardrail fire and records the log."""
import threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ..common import llm
from ..common.config import MAX_STEPS
from ..common.trace import Trace
from ..task3_summary.manager import ContextManager

class Slow(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        time.sleep(1)
    def log_message(self, *args) -> None:
        pass

def attempt(action, trace: Trace) -> None:
    try:
        action()
    except (llm.BudgetError, llm.ContextLengthError, llm.TransientError, llm.InvalidOutput) as e:
        trace.log("handled", type=type(e).__name__, message=str(e))

def main() -> None:
    trace = Trace("guardrails", echo=True)
    hi = [{"role": "user", "content": "hi"}]
    server = ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    slow = lambda m, n: llm.http_call(m, n, timeout=0.2, url=url)
    attempt(lambda: llm.call(hi, trace, transport=slow, backoff=0.1), trace)   # timeout + retry
    attempt(lambda: llm.call(hi, trace, transport=lambda m, n: "  "), trace)   # validation
    attempt(lambda: llm.call([{"role": "user", "content": "x" * 9000}], trace), trace)  # budget
    cm = ContextManager("s", trace)
    cm.turns = MAX_STEPS
    attempt(lambda: cm.ask("one more"), trace)                                 # step limit
    server.shutdown()
    trace.save()

if __name__ == "__main__":
    main()
