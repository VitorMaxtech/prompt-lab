"""Run a prompt version over the test cases and score it.

DEVNOTE 04: a prompt change is only an improvement if the numbers say so.
"""

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .extract import Extraction, extract
from .llm import LLM
from .order import Line, Order
from .prompts import PromptVersion

CASES_FILE = Path(__file__).resolve().parent.parent / "evals" / "cases.jsonl"


@dataclass(frozen=True)
class Case:
    id: str
    message: str
    status: str
    items: tuple[tuple[tuple[str, ...], str | None, int], ...] = ()
    notes_contain: tuple[str, ...] = ()  # words that must appear in some item's notes
    tags: tuple[str, ...] = ()


def load_cases(path: Path = CASES_FILE) -> list[Case]:
    cases = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        d = json.loads(line)
        items = tuple((tuple(i["flavors"]), i.get("size"), i["quantity"]) for i in d.get("items", []))
        cases.append(Case(
            id=d["id"], message=d["message"], status=d["status"], items=items,
            notes_contain=tuple(d.get("notes_contain", [])), tags=tuple(d.get("tags", [])),
        ))
    return cases


def _canonical(lines: tuple[Line, ...]) -> Counter:
    """Order-independent form: line order doesn't matter, half-and-half order doesn't
    matter, and two identical lines count the same as one line with quantity 2."""
    counts: Counter = Counter()
    for line in lines:
        counts[(tuple(sorted(line.flavors)), line.size)] += line.quantity
    return counts


def _expected_canonical(case: Case) -> Counter:
    counts: Counter = Counter()
    for flavors, size, qty in case.items:
        counts[(tuple(sorted(flavors)), size)] += qty
    return counts


@dataclass
class CaseResult:
    case: Case
    extraction: Extraction
    status_ok: bool
    items_ok: bool
    notes_ok: bool

    @property
    def passed(self) -> bool:
        return self.status_ok and self.items_ok and self.notes_ok


def score(case: Case, extraction: Extraction) -> CaseResult:
    order: Order | None = extraction.order
    if order is None:
        return CaseResult(case, extraction, False, False, False)
    status_ok = order.status == case.status
    items_ok = case.status != "ok" or _canonical(order.lines) == _expected_canonical(case)
    all_notes = " ".join(line.notes.lower() for line in order.lines)
    notes_ok = all(word.lower() in all_notes for word in case.notes_contain)
    return CaseResult(case, extraction, status_ok, items_ok, notes_ok)


@dataclass
class Report:
    version: PromptVersion
    results: list[CaseResult] = field(default_factory=list)

    def rate(self, predicate) -> float:
        return sum(1 for r in self.results if predicate(r)) / len(self.results) if self.results else 0.0

    @property
    def summary(self) -> dict[str, Any]:
        n = len(self.results)
        return {
            "version": self.version.name,
            "cases": n,
            "pass": f"{self.rate(lambda r: r.passed):.0%}",
            "status": f"{self.rate(lambda r: r.status_ok):.0%}",
            "items": f"{self.rate(lambda r: r.items_ok):.0%}",
            "valid 1st try": f"{self.rate(lambda r: r.extraction.first_try_valid):.0%}",
            "avg tokens": round(
                sum(r.extraction.input_tokens + r.extraction.output_tokens for r in self.results) / max(n, 1)
            ),
        }


def run_eval(llm: LLM, version: PromptVersion, cases: list[Case], on_result=None) -> Report:
    report = Report(version)
    for case in cases:
        result = score(case, extract(llm, version, case.message))
        report.results.append(result)
        if on_result:
            on_result(result)
    return report


def format_table(rows: list[dict[str, Any]]) -> str:
    """A plain-text table, so results can be pasted into a README."""
    if not rows:
        return ""
    headers = list(rows[0])
    widths = [max(len(str(h)), *(len(str(r[h])) for r in rows)) for h in headers]
    line = lambda values: "| " + " | ".join(str(v).ljust(w) for v, w in zip(values, widths)) + " |"
    sep = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    return "\n".join([line(headers), sep, *(line([r[h] for h in headers]) for r in rows)])
