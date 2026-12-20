"""Podsumowanie EPUBCheck bez tekstów komunikatów i ścieżek."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


def podsumuj(status, log):
    kody = Counter(re.findall(r"(?:ERROR|WARNING|FATAL|INFO)\(([A-Z]{2,6}-[0-9]{3})\)", log))
    return {"exit": status, "codes": dict(kody)}


if __name__ == "__main__":
    print(json.dumps(podsumuj(int(sys.argv[1]), Path(sys.argv[2]).read_text(errors="replace"))))
