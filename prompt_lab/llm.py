"""The only file that talks to the Anthropic API.

DEVNOTE 05: everything else depends on the small `LLM` protocol below, so the
tests use a fake model and never spend money or need a key.
"""

from dataclasses import dataclass
from typing import Any, Protocol

DEFAULT_MODEL = "claude-opus-5-5"
# Extraction is a simple task: low effort keeps it fast and cheap.
# Measure before raising it (DEVNOTE 04).
DEFAULT_EFFORT = "low"


@dataclass(frozen=True)
class Reply:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMError(Exception):
    """The model didn't produce a usable answer (refusal, cut off)."""


class LLM(Protocol):
    def complete(
        self, system: str, messages: list[dict[str, Any]], schema: dict[str, Any] | None = None
    ) -> Reply: ...


class AnthropicLLM:
    def __init__(self, model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT, client: Any = None) -> None:
        if client is None:
            import anthropic  # imported here so `show` and the tests don't need it

            # Credentials come from the environment (ANTHROPIC_API_KEY or an
            # `ant auth login` profile). Never hard-code a key.
            client = anthropic.Anthropic()
        self._client = client
        self.model = model
        self.effort = effort

    def complete(
        self, system: str, messages: list[dict[str, Any]], schema: dict[str, Any] | None = None
    ) -> Reply:
        output_config: dict[str, Any] = {"effort": self.effort}
        if schema is not None:
            output_config["format"] = {"type": "json_schema", "schema": schema}

        response = self._client.beta.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system,
            messages=messages,
            output_config=output_config,
            # If a safety classifier declines, the API retries on a fallback
            # model inside the same call instead of failing.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )

        if response.stop_reason == "refusal":
            raise LLMError("the model declined to answer")
        if response.stop_reason == "max_tokens":
            raise LLMError("the answer was cut off (max_tokens)")

        text = "".join(block.text for block in response.content if block.type == "text")
        return Reply(text, response.usage.input_tokens, response.usage.output_tokens)
