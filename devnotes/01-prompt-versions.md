# 01 · Three prompt versions, one change each

## What

The task: turn a WhatsApp message like *"1 grande metade portuguesa metade 4 queijos + 2 latinhas de coca"* into an order the pizzeria's system can use.

| Version | What changes | Idea being tested |
| --- | --- | --- |
| v1 | one sentence: "Turn the customer's message into a pizza order in JSON." | the baseline: what the model does with no context |
| v2 | role, menu, rules, 4 examples | **specification**: the model can only follow rules it was given |
| v3 | v2 + JSON schema enforced by the API | **constraint**: valid JSON guaranteed, not hoped for |

`python -m prompt_lab show v1` (or v2, v3) prints each one, free, without calling the API.

## Why

- **One change per version** is how you learn what actually helped. If v2 changed the rules *and* the examples *and* the model at once, a better score wouldn't tell you which one mattered.
- **v1 is expected to fail**, and that's the point. Without the menu, the model invents ids (`"pizza_calabresa"`, `"coca-cola"`); without rules, it doesn't know "pequena" means "broto" in this pizzeria. Its failures show *why* each part of v2 exists.
- Keeping versions as **data** (`VERSIONS` dict) lets the eval run all of them with the same code.

## Trade-offs

- Real prompt work has many more iterations (v2.1, v2.2…). Here three versions keep the story readable.
- Same model and effort for every version, on purpose. Comparing models is a separate experiment (`--model`, `--effort`).

## Study

1. Before running anything, predict v1's score on each tag (`basic`, `drinks`, `half`, `safety`…). Then run it and compare.
2. Which v1 failures does the schema in v3 fix *alone*, without the rules from v2? Design a v1.5 (v1 + schema) to find out.
3. **Exercise:** add a v4 that changes exactly one thing in v3, and justify the hypothesis before measuring.
