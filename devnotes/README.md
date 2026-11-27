# Devnotes: prompt-lab

Short notes on **what** was done and **why**. In the code, `# DEVNOTE NN` points to the note that explains that part.

| # | Note | Where in the code |
| --- | --- | --- |
| 01 | [Three prompt versions, one change each](01-prompt-versions.md) | `prompts.py` |
| 02 | [Anatomy of the v2 prompt](02-prompt-anatomy.md) | `V2_SYSTEM`, `RULES`, `EXAMPLES` |
| 03 | [Structured output: schema for shape, code for rules](03-structured-output.md) | `ORDER_SCHEMA`, `parse_order` |
| 04 | [Evals: measure, don't guess](04-evals.md) | `evals.py`, `evals/cases.jsonl` |
| 05 | [Retries, failures and testing without the API](05-retries-and-testing.md) | `extract.py`, `llm.py`, `tests/` |

These notes are the closest thing in this portfolio to the AI trainer job itself: judging model output against clear criteria, and explaining why.
