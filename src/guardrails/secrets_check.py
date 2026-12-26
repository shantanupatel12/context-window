import re, sys
from pathlib import Path

KEY = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|gsk_[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_\-]{30,})")

def main() -> None:
    skip = {".venv", ".git"}
    hits = [str(p) for p in Path(".").rglob("*")
            if p.is_file() and not skip & set(p.parts) and KEY.search(p.read_text(errors="ignore"))]
    print("Possible keys in:", hits) if hits else print("OK: no API keys found")
    sys.exit(1 if hits else 0)

if __name__ == "__main__":
    main()
