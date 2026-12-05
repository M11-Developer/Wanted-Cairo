#!/usr/bin/env python3
"""WANTED: CAIRO — static C# validation: tree-sitter syntax + rough API cross-check."""
import re
import sys
from pathlib import Path

from tree_sitter_languages import get_parser

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = sorted((ROOT / "Assets" / "Scripts").glob("*.cs"))
parser = get_parser("c_sharp")


def walk(node):
    yield node
    for c in node.children:
        yield from walk(c)


def check_syntax(errors):
    for path in SCRIPTS:
        src = path.read_bytes()
        tree = parser.parse(src)
        for n in walk(tree.root_node):
            if n.type == "ERROR" or n.is_missing:
                line = src[:n.start_byte].count(b"\n") + 1
                snippet = src[n.start_byte:n.end_byte][:80].decode("utf8", "replace")
                errors.append(f"{path.name}:{line}: syntax {n.type}: {snippet!r}")


def collect_members():
    """class -> set of member names (methods/fields/props) defined in Wesh sources."""
    members = {}
    for path in SCRIPTS:
        text = path.read_text(encoding="utf8")
        for cls in re.findall(r"\b(?:class|static class)\s+(\w+)", text):
            members.setdefault(cls, set())
        # naive: names following class-ish scopes — collect all identifiers defined as
        # method signatures / fields across file and attribute to every class in file
        names = set(re.findall(r"\b(?:public|private|protected|internal)?\s*(?:static\s+)?(?:async\s+)?[\w<>\[\],.]+\s+(\w+)\s*\(", text))
        names |= set(re.findall(r"\b(?:public|private|protected|internal)[\w\s<>\[\],.]*?\s+(\w+)\s*(?:=|;)", text))
        for cls in re.findall(r"\b(?:class|static class)\s+(\w+)", text):
            members[cls] |= names
    return members


def check_calls(errors, members):
    known = {k: v for k, v in members.items()}
    call_re = re.compile(r"\b(" + "|".join(sorted(known, key=len, reverse=True)) + r")\.(\w+)\s*\(")
    for path in SCRIPTS:
        for i, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
            if line.strip().startswith("//"):
                continue
            for m in call_re.finditer(line):
                cls, meth = m.group(1), m.group(2)
                if meth in ("I", "Instance"):  # singleton accessors may be props
                    continue
                if meth not in known[cls]:
                    errors.append(f"{path.name}:{i}: {cls}.{meth}() not found in {cls} definitions")


def main():
    errors = []
    check_syntax(errors)
    members = collect_members()
    # only report API misses for fields/methods with distinctive prefixes to reduce noise
    api_errors = []
    check_calls(api_errors, members)
    real_api = [e for e in api_errors if not re.search(r"\.(Awake|Start|Update|LateUpdate|OnEnable|OnTrigger|OnCollision|OnDestroy|OnDrawGizmos)\b", e)]

    print(f"parsed {len(SCRIPTS)} files")
    if errors:
        print(f"\n== SYNTAX ({len(errors)}) ==")
        for e in errors[:60]:
            print(" ", e)
    if real_api:
        print(f"\n== API cross-check candidates ({len(real_api)}) — review manually ==")
        for e in real_api[:60]:
            print(" ", e)
    if not errors:
        print("syntax: PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
