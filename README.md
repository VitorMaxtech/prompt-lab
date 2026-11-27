# 🧪 prompt-lab

A **prompt engineering lab** in Python with the Anthropic SDK. The task: turn informal WhatsApp messages from pizzeria customers (in Brazilian Portuguese, with slang and typos) into structured orders. Then **measure** three prompt versions against an eval set.

```
"1 grande metade portuguesa metade 4 queijos + 2 latinhas de coca"
        ↓
{"status": "ok", "items": [
  {"flavors": ["portuguesa", "quatro_queijos"], "size": "grande", "quantity": 1, "notes": ""},
  {"flavors": ["coca_lata"], "size": null, "quantity": 2, "notes": ""}]}
```

## Highlights

- **Three prompt versions, one change each:** naive → specified (role, menu, rules, few-shot) → structured (JSON schema enforced by the API) ([note 01](devnotes/01-prompt-versions.md), [note 02](devnotes/02-prompt-anatomy.md)).
- **Schema for shape, code for rules:** the schema's flavor enum is generated from the menu; Python checks what the schema can't ([note 03](devnotes/03-structured-output.md)).
- **An eval set of 22 cases** in Portuguese: half-and-half, default sizes, ambiguous drinks, typos, off-topic messages and a prompt injection, scored by meaning rather than text ([note 04](devnotes/04-evals.md)).
- **One corrective retry** that shows the model exactly what was wrong ([note 05](devnotes/05-retries-and-testing.md)).
- **27 tests with zero API calls,** thanks to a one-method `LLM` protocol and a scripted fake model.
- The client uses current API features: Claude Opus 5.5, adaptive thinking with `effort: low`, structured outputs and server-side refusal fallbacks.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python -m unittest -v               # 27 tests, free, no key needed
.venv/bin/python -m prompt_lab show v2        # read a prompt, free
```

Calling the model needs an Anthropic API key (`export ANTHROPIC_API_KEY=...`) and **costs money**:

```bash
.venv/bin/python -m prompt_lab extract "uma calabreza grandi e uma coca lata"
.venv/bin/python -m prompt_lab eval --limit 5     # cheap smoke run
.venv/bin/python -m prompt_lab eval               # all versions, all 22 cases
```

## Results

*Not run yet.* Paste the table printed by `python -m prompt_lab eval` here, with the date, model and effort.

## Structure

```
prompt_lab/
  menu.py       the menu: one source for prompt, schema and validator
  order.py      Order types, JSON schema, business-rule validation
  prompts.py    v1, v2, v3
  llm.py        the only file that calls the Anthropic API
  extract.py    message → validated Order, with one corrective retry
  evals.py      load cases, score by meaning, report
  __main__.py   command line: show, extract, eval
evals/cases.jsonl    22 test messages with expected answers
tests/               offline tests with a scripted fake model
devnotes/            what was done and why, with study exercises
```

Builds on [pizzaria-api](https://github.com/VitorMaxtech/pizzaria-api): the next step would be posting the validated order to that API.
