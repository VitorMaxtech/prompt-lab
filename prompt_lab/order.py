"""What a parsed order looks like, and the rules it must follow.

DEVNOTE 03: the JSON schema guarantees the SHAPE of the model's answer.
This module checks the BUSINESS RULES the schema can't express.
"""

from dataclasses import dataclass, field
from typing import Any

from .menu import DRINKS, MAX_QUANTITY, PIZZAS, SIZES

STATUSES = ("ok", "needs_clarification", "not_an_order")


@dataclass(frozen=True)
class Line:
    flavors: tuple[str, ...]  # one id, or two pizza ids for half-and-half
    size: str | None  # None for drinks
    quantity: int
    notes: str = ""


@dataclass(frozen=True)
class Order:
    status: str
    lines: tuple[Line, ...] = ()
    question: str | None = None  # what to ask the customer when unclear


@dataclass
class Invalid(Exception):
    problems: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return "; ".join(self.problems)


# The JSON schema sent to the API (prompt v3). Built from the menu, so the
# model literally cannot answer with a flavor that doesn't exist.
ORDER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": list(STATUSES)},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "flavors": {
                        "type": "array",
                        "items": {"type": "string", "enum": [*PIZZAS, *DRINKS]},
                    },
                    "size": {"anyOf": [{"type": "string", "enum": list(SIZES)}, {"type": "null"}]},
                    "quantity": {"type": "integer"},
                    "notes": {"type": "string"},
                },
                "required": ["flavors", "size", "quantity", "notes"],
                "additionalProperties": False,
            },
        },
        "question": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "required": ["status", "items", "question"],
    "additionalProperties": False,
}


def parse_order(data: Any) -> Order:
    """Turns the model's JSON into an Order, or raises Invalid with every problem found."""
    problems: list[str] = []
    if not isinstance(data, dict):
        raise Invalid(["the answer must be a JSON object"])

    status = data.get("status")
    if status not in STATUSES:
        problems.append(f"status must be one of {', '.join(STATUSES)}")

    raw_items = data.get("items")
    if not isinstance(raw_items, list):
        problems.append("items must be a list")
        raw_items = []

    lines: list[Line] = []
    for n, raw in enumerate(raw_items, start=1):
        line, line_problems = _parse_line(raw)
        problems += [f"item {n}: {p}" for p in line_problems]
        if line:
            lines.append(line)

    question = data.get("question")
    if question is not None and not isinstance(question, str):
        problems.append("question must be a string or null")

    # Rules that tie the fields together.
    if status == "ok" and not lines:
        problems.append("an 'ok' order needs at least one item")
    if status != "ok" and lines:
        problems.append(f"a '{status}' answer must have no items")
    if status == "needs_clarification" and not (question or "").strip():
        problems.append("needs_clarification must include a question for the customer")

    if problems:
        raise Invalid(problems)
    return Order(status=status, lines=tuple(lines), question=question)


def _parse_line(raw: Any) -> tuple[Line | None, list[str]]:
    if not isinstance(raw, dict):
        return None, ["must be an object"]
    problems: list[str] = []

    flavors = raw.get("flavors")
    if not isinstance(flavors, list) or not flavors or not all(isinstance(f, str) for f in flavors):
        return None, ["flavors must be a non-empty list of ids"]
    unknown = [f for f in flavors if f not in PIZZAS and f not in DRINKS]
    if unknown:
        problems.append(f"unknown id(s): {', '.join(unknown)}")

    is_pizza = all(f in PIZZAS for f in flavors)
    is_drink = len(flavors) == 1 and flavors[0] in DRINKS
    if not unknown and not (is_pizza or is_drink):
        problems.append("half-and-half is only for pizzas")
    if len(flavors) > 2:
        problems.append("at most two flavors (half-and-half)")

    size = raw.get("size")
    if is_pizza and size not in SIZES:
        problems.append(f"a pizza needs size {' or '.join(SIZES)}")
    if is_drink and size is not None:
        problems.append("drinks have no size (use null)")

    quantity = raw.get("quantity")
    if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= MAX_QUANTITY:
        problems.append(f"quantity must be an integer from 1 to {MAX_QUANTITY}")

    notes = raw.get("notes", "")
    if not isinstance(notes, str):
        problems.append("notes must be a string")

    if problems:
        return None, problems
    return Line(tuple(flavors), size, quantity, notes.strip()), []
