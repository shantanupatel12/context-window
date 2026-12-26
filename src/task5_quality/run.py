from ..common import llm
from ..common.trace import Trace
from ..task3_summary.manager import ContextManager

FACTS = {"project code": "ORION-42", "budget": "75000 rupees", "deadline": "14 March",
         "favourite language": "Python", "mentor": "Priya"}

def evaluate(summarise: bool) -> list[bool]:
    mode = "summary" if summarise else "truncate"
    trace = Trace(f"task5_{mode}")
    cm = ContextManager("Answer from the conversation. If unknown, say I don't know.", trace, summarise)
    for topic, value in FACTS.items():
        cm.ask(f"My {topic} is {value}.")
    for i in range(30):
        cm.ask(f"Filler {i}: " + "unrelated chat " * 25)
    scores = []
    for topic, value in FACTS.items():
        question = {"role": "user", "content": f"What is my {topic}?"}
        answer = llm.call(cm.build(cm.history + [question]), trace)
        cm.history.pop()  # questions do not stay in the history
        scores.append(value.lower() in answer.lower())
        trace.log("recall", topic=topic, expected=value, answer=answer[:200], correct=scores[-1])
    trace.save()
    return scores

def main() -> None:
    print("MODE:", "real model" if llm.is_real() else "offline stand-in (not a real LLM)")
    truncate, summary = evaluate(False), evaluate(True)
    print(f"{'question':22}{'truncation':12}summary")
    for topic, a, b in zip(FACTS, truncate, summary):
        print(f"{topic:22}{'PASS' if a else 'FAIL':12}{'PASS' if b else 'FAIL'}")
    print(f"{'score':22}{f'{sum(truncate)}/5':12}{sum(summary)}/5")

if __name__ == "__main__":
    main()
