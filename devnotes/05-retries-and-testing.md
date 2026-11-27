# 05 · Retries, failures and testing without the API

## What

- **One corrective retry:** if the answer is invalid, `extract` sends the model its own answer back plus the exact problems ("item 1: unknown id(s): bacon"), and asks again. At most 2 attempts.
- **Failures that are not retried:** a refusal or a cut-off answer (`LLMError`) stops immediately.
- **`llm.py` is the only file that imports `anthropic`.** Everything else depends on a tiny `LLM` protocol with one method, `complete(system, messages, schema)`.
- **27 tests, zero API calls:** a `ScriptedLLM` returns pre-written answers and records what it was sent. A stand-in for the SDK client checks the request we build (model, effort, schema, fallbacks).

## Why

- **Specific feedback beats "try again".** The model sees what it wrote and why it was rejected, like a code review comment. Most invalid answers are fixed on the second attempt.
- **But retries are a cost and a symptom.** Each one is another paid call and more latency. That's why the eval reports "valid on first try": a good prompt shouldn't need them.
- **Retrying a refusal is pointless** (it would refuse again). The request already enables server-side fallbacks, so a safety decline is retried on a fallback model by the API itself.
- **The protocol keeps tests free and deterministic.** Prompt logic, retries and scoring are tested without a key, without network and without spending money. The only untested part is "does Claude answer well", which is exactly what the eval measures.
- **Recording the calls** lets tests check *what we sent*: that the customer's text is wrapped in tags, that only v3 sends a schema, that the retry includes the assistant's previous answer.

## Trade-offs

- The fake model only returns what we scripted, so the tests can't catch a prompt that confuses the real model. Tests check the plumbing; evals check the behavior.
- No caching yet: the same system prompt is billed fully on every call (see note 02).

## Study

1. Why is the retry message a new **user** turn after an **assistant** turn, instead of editing the original prompt?
2. What could go wrong if `MAX_ATTEMPTS` were 5? Think about cost and about a model stuck on the same mistake.
3. **Exercise:** add prompt caching to the system prompt and log `cache_read_input_tokens`. How much cheaper is the second request?
4. **Exercise:** write a test where the first answer has two problems and the second fixes only one. What should `extract` return?
