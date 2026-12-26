OVERHEAD = 4  # per message, for role and separators

def count_tokens(text: str) -> int:
    """Upper bound: a byte-level tokenizer never makes more tokens than UTF-8 bytes."""
    return len(text.encode("utf-8"))

def budget(messages: list[dict]) -> int:
    return sum(count_tokens(m["content"]) + OVERHEAD for m in messages)

def clip(text: str, limit: int) -> str:
    return text.encode("utf-8")[:limit].decode("utf-8", "ignore")
