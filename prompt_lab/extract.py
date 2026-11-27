"""Message in, validated Order out, with one corrective retry."""

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .llm import LLM, LLMError
from .order import Invalid, Order, parse_order
from .prompts import PromptVersion, user_message

MAX_ATTEMPTS = 2

_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)


@dataclass
class Extraction:
    order: Order | None
    attempts: int
    problems: list[str] = field(default_factory=list)  # from the last failed attempt
    raw: list[str] = field(default_factory=list)  # every raw answer, for debugging
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def first_try_valid(self) -> bool:
        return self.order is not None and self.attempts == 1


def parse_answer(text: str) -> Any:
    """JSON from the model's text. Tolerates a ```json fence, which v1 often adds."""
    text = text.strip()
    match = _FENCE.match(text)
    if match:
        text = match.group(1)
    return json.loads(text)


def extract(llm: LLM, version: PromptVersion, customer_text: str) -> Extraction:
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_message(customer_text)}]
    result = Extraction(order=None, attempts=0)

    while result.attempts < MAX_ATTEMPTS:
        result.attempts += 1
        try:
            reply = llm.complete(version.system, messages, version.schema)
        except LLMError as e:
            result.problems = [str(e)]
            return result
        result.raw.append(reply.text)
        result.input_tokens += reply.input_tokens
        result.output_tokens += reply.output_tokens

        try:
            result.order = parse_order(parse_answer(reply.text))
            result.problems = []
            return result
        except json.JSONDecodeError as e:
            result.problems = [f"invalid JSON: {e.msg} (line {e.lineno}, column {e.colno})"]
        except Invalid as e:
            result.problems = e.problems

        # DEVNOTE 05: show the model its own answer and exactly what was wrong.
        # A specific error message fixes far more than "try again".
        messages += [
            {"role": "assistant", "content": reply.text},
            {
                "role": "user",
                "content": "Your answer was rejected by the ordering system:\n- "
                + "\n- ".join(result.problems)
                + "\nAnswer again with only the corrected JSON object.",
            },
        ]
    return result
