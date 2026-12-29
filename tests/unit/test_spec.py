"""The diagram and the specification must describe the same boxes and lines."""
import re
from pathlib import Path

DOCS = Path(__file__).parents[2] / "docs"
DOT = (DOCS / "pRSI_graph.dot").read_text("utf-8")
SPEC = (DOCS / "spec.md").read_text("utf-8")
ROWS = {m[1]: m[2] for m in re.finditer(r"^\| `([A-Z0-9]+)` \|.*\|([^|]*)\|$", SPEC, re.M)}


def lines_in_diagram():
    lines = set()
    for raw in DOT.split("layout helpers")[0].splitlines():
        text = re.sub(r'"[^"]*"', '""', raw)
        for statement in re.sub(r"\[[^\]]*\]", "", text).split(";"):
            if "->" in statement:
                names = [n.strip() for n in statement.split("->")]
                back = "dir=back" in raw
                for a, b in zip(names, names[1:]):
                    lines.add((b, a) if back else (a, b))
    return lines - {("S2", "ST")}


def test_same_boxes():
    boxes = set(re.findall(r"^\s+([A-Z][A-Z0-9]*)\s+\[", DOT, re.M)) - {"KEY", "SPX"}
    assert boxes == set(ROWS)


def test_same_lines():
    spec = {(a, b) for a, cell in ROWS.items() for b in re.findall(r"`([A-Z0-9]+)`", cell)}
    assert spec == lines_in_diagram()
