# 03 · Structured output: schema for shape, code for rules

## What

- v3 sends `ORDER_SCHEMA` as `output_config.format` (`type: "json_schema"`). The API then **guarantees** the answer is valid JSON matching the schema: the right keys, the right types, and flavor ids only from the menu (the schema has an `enum` built from `menu.py`).
- After that, `parse_order` in Python checks the **business rules** the schema can't express:
  - a pizza needs a size, a drink must not have one;
  - half-and-half only for pizzas, at most two flavors;
  - quantity from 1 to 20;
  - `ok` needs items; `needs_clarification` needs a question and no items.
- `parse_order` collects **every** problem before raising, not just the first.

## Why

- **"Please answer in JSON" is a request; a schema is a contract.** v1 and v2 sometimes wrap JSON in a markdown fence or add a friendly sentence. `parse_answer` tolerates the fence, but text around the JSON is rejected (there's a test). With v3 that class of failure disappears.
- **One source of truth:** the menu generates the prompt text, the schema enum *and* the validator. Adding a flavor in `menu.py` updates all three; a test checks the enum matches the menu.
- **The schema can't do everything.** Rules that depend on *combinations* of fields ("if it's a drink, size must be null") are easier and clearer in code. Never trust the model's output just because it parsed.
- **All problems at once** matters for the retry (note 05): the model gets the full list and can fix everything in one go.

## Trade-offs

- Structured outputs only work with schemas the API supports; very complex schemas may need simplifying.
- Validation in Python duplicates some knowledge from the prompt rules. That's deliberate: the prompt *asks*, the code *checks*.

## Study

1. Which `parse_order` checks can never fail in v3, because the schema already guarantees them? Which still can?
2. Why is `quantity` just `"type": "integer"` in the schema, and the 1–20 range checked in Python?
3. **Exercise:** add a "massa" (crust) option: `tradicional` or `integral`, pizzas only. Update the menu, schema, validator, prompt rules, one example and two eval cases. Which file did you forget first?
