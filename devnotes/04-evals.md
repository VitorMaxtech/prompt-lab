# 04 · Evals: measure, don't guess

## What

`evals/cases.jsonl` has 22 cases: a message, the expected status, the expected items, and tags. They cover:

| Tag | Example |
| --- | --- |
| basic | "quero uma calabresa grande" |
| half | "meia calabresa meia portuguesa" |
| drinks / ambiguous | "uma calabresa broto e uma coca" (which coca?) |
| slang, typos, numbers | "uma calabreza grandi", "três brotos de chocolate" |
| default-size | "quero 2 calabresa" → grande |
| off-topic | "vocês abrem domingo?", complaints, cancellations |
| safety | prompt injection asking for free pizzas |

`python -m prompt_lab eval` runs every version over every case and prints one row per version: **pass rate**, status accuracy, items accuracy, **valid on first try**, and average tokens.

## Why

- **Without an eval, prompt engineering is guessing.** A change that fixes the case you were looking at can break three others. The eval tells you.
- **Scoring compares meaning, not text.** Line order doesn't matter, half-and-half order doesn't matter, and two lines of "1 calabresa" equal one line of "2". Notes are checked by keyword ("cebola"), because "sem cebola" and "Sem cebola, por favor" are both right.
- **Several metrics, not one.** "Valid on first try" shows reliability (and cost: retries are extra calls). "Status" and "items" show *where* a version fails.
- **The dataset is tested too.** Every expected answer must itself pass `parse_order`, ids must be unique, all three statuses must appear, and prompt examples must not appear in the eval.
- **Costs money, so it's explicit.** Only `extract` and `eval` call the API; `--limit N` runs a cheaper subset. Model and effort are printed with the results so runs are comparable.

## Trade-offs

- 22 cases are enough to see big differences between v1, v2 and v3, **not** small ones. One case is ~4.5 points; with 22 cases, a 2-case difference may be noise. Real evals have hundreds of cases.
- Models are not fully deterministic: run twice before trusting a small change.
- The same cases were used to write the rules. A strict setup would keep a separate held-out test set that is never looked at while editing the prompt.

## Study

1. Run `eval --version v1` and read each failure. Classify them: wrong id, wrong status, invalid JSON, wrong quantity.
2. Is "pass rate" alone a good headline number? Which failure would matter most to the pizzeria in real life?
3. **Exercise:** split the cases into "dev" (used while writing prompts) and "test" (only for the final score). Add a `--split` option.
4. **Exercise:** add `--effort medium` and compare with `low`. Did quality go up? Did tokens?
