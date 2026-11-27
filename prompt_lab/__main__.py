"""Command line.

  python -m prompt_lab show v3                       print a prompt (free, no API)
  python -m prompt_lab extract "uma calabresa grande" [--version v3]
  python -m prompt_lab eval [--version all] [--limit N]

`extract` and `eval` call the Anthropic API and cost money (DEVNOTE 04).
"""

import argparse
import json
import sys

from .evals import format_table, load_cases, run_eval
from .extract import extract
from .llm import DEFAULT_EFFORT, DEFAULT_MODEL, AnthropicLLM
from .prompts import VERSIONS


def main() -> None:
    parser = argparse.ArgumentParser(prog="prompt_lab", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--effort", default=DEFAULT_EFFORT, choices=["low", "medium", "high", "xhigh", "max"])
    sub = parser.add_subparsers(dest="command", required=True)

    p_show = sub.add_parser("show", help="print a prompt version")
    p_show.add_argument("version", choices=list(VERSIONS))

    p_extract = sub.add_parser("extract", help="parse one message")
    p_extract.add_argument("message")
    p_extract.add_argument("--version", default="v3", choices=list(VERSIONS))

    p_eval = sub.add_parser("eval", help="score prompt versions on evals/cases.jsonl")
    p_eval.add_argument("--version", default="all", choices=["all", *VERSIONS])
    p_eval.add_argument("--limit", type=int, help="only the first N cases (cheaper)")

    args = parser.parse_args()

    if args.command == "show":
        v = VERSIONS[args.version]
        print(f"# {v.name}: {v.description}\n\n{v.system}")
        if v.schema:
            print("\n# JSON schema (output_config.format)\n" + json.dumps(v.schema, indent=2))
        return

    llm = AnthropicLLM(model=args.model, effort=args.effort)

    if args.command == "extract":
        result = extract(llm, VERSIONS[args.version], args.message)
        if result.order is None:
            print("Failed after", result.attempts, "attempt(s):", "; ".join(result.problems))
            sys.exit(1)
        print(json.dumps(result.order, default=lambda o: o.__dict__, ensure_ascii=False, indent=2))
        print(f"\n(attempts: {result.attempts}, tokens: {result.input_tokens} in / {result.output_tokens} out)")
        return

    cases = load_cases()[: args.limit] if args.limit else load_cases()
    names = list(VERSIONS) if args.version == "all" else [args.version]
    summaries = []
    for name in names:
        print(f"\n{name}: ", end="", flush=True)
        report = run_eval(llm, VERSIONS[name], cases,
                          on_result=lambda r: print("." if r.passed else "F", end="", flush=True))
        print()
        for r in report.results:
            if not r.passed:
                got = r.extraction.order.status if r.extraction.order else "invalid: " + "; ".join(r.extraction.problems)
                print(f"  FAIL {r.case.id}: expected {r.case.status}, got {got}")
        summaries.append(report.summary)
    print(f"\nModel: {args.model}, effort: {args.effort}\n")
    print(format_table(summaries))


if __name__ == "__main__":
    main()
