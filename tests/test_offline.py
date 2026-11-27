"""Everything that can be tested without calling the API.

DEVNOTE 05: a scripted fake model replaces Claude, so these tests are free,
fast and deterministic.
"""

import json
import unittest
from typing import Any

from prompt_lab.evals import Case, load_cases, run_eval, score
from prompt_lab.extract import Extraction, extract, parse_answer
from prompt_lab.llm import LLMError, Reply
from prompt_lab.menu import DRINKS, PIZZAS
from prompt_lab.order import ORDER_SCHEMA, Invalid, Line, Order, parse_order
from prompt_lab.prompts import EXAMPLES, VERSIONS


class ScriptedLLM:
    """Returns pre-written answers in order and records what it was asked."""

    def __init__(self, *answers: str | Exception) -> None:
        self.answers = list(answers)
        self.calls: list[dict[str, Any]] = []

    def complete(self, system, messages, schema=None) -> Reply:
        self.calls.append({"system": system, "messages": [dict(m) for m in messages], "schema": schema})
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return Reply(answer, input_tokens=100, output_tokens=20)


def ok_answer(*items: dict) -> str:
    return json.dumps({"status": "ok", "question": None, "items": list(items)})


CALABRESA = {"flavors": ["calabresa"], "size": "grande", "quantity": 1, "notes": ""}


class OrderValidationTests(unittest.TestCase):
    def test_valid_order(self):
        order = parse_order(json.loads(ok_answer(CALABRESA)))
        self.assertEqual(order.lines, (Line(("calabresa",), "grande", 1, ""),))

    def test_collects_every_problem_at_once(self):
        with self.assertRaises(Invalid) as ctx:
            parse_order({"status": "ok", "question": None, "items": [
                {"flavors": ["bacon"], "size": "grande", "quantity": 1, "notes": ""},
                {"flavors": ["calabresa"], "size": "media", "quantity": 0, "notes": ""},
            ]})
        problems = ctx.exception.problems
        self.assertTrue(any("bacon" in p for p in problems))
        self.assertTrue(any("size" in p for p in problems))
        self.assertTrue(any("quantity" in p for p in problems))

    def test_business_rules_the_schema_cannot_express(self):
        bad = {
            "drink with size": {"flavors": ["agua"], "size": "grande", "quantity": 1, "notes": ""},
            "pizza without size": {"flavors": ["mussarela"], "size": None, "quantity": 1, "notes": ""},
            "half pizza half drink": {"flavors": ["calabresa", "agua"], "size": "grande", "quantity": 1, "notes": ""},
            "three flavors": {"flavors": ["calabresa", "mussarela", "margherita"], "size": "grande",
                              "quantity": 1, "notes": ""},
            "quantity 21": {**CALABRESA, "quantity": 21},
            "quantity as bool": {**CALABRESA, "quantity": True},
        }
        for label, item in bad.items():
            with self.subTest(label), self.assertRaises(Invalid):
                parse_order({"status": "ok", "question": None, "items": [item]})

    def test_status_and_items_must_agree(self):
        cases = {
            "ok without items": {"status": "ok", "question": None, "items": []},
            "clarification with items": {"status": "needs_clarification", "question": "?", "items": [CALABRESA]},
            "clarification without question": {"status": "needs_clarification", "question": None, "items": []},
        }
        for label, data in cases.items():
            with self.subTest(label), self.assertRaises(Invalid):
                parse_order(data)


class ParseAnswerTests(unittest.TestCase):
    def test_plain_and_fenced_json(self):
        for text in ('{"a": 1}', '```json\n{"a": 1}\n```', '```\n{"a": 1}\n```', '  {"a": 1}  '):
            with self.subTest(text=text):
                self.assertEqual(parse_answer(text), {"a": 1})

    def test_text_around_json_is_rejected(self):
        with self.assertRaises(json.JSONDecodeError):
            parse_answer('Here is your order: {"a": 1}')


class ExtractTests(unittest.TestCase):
    def test_valid_on_first_try(self):
        llm = ScriptedLLM(ok_answer(CALABRESA))
        result = extract(llm, VERSIONS["v3"], "uma calabresa")
        self.assertTrue(result.first_try_valid)
        self.assertEqual(len(llm.calls), 1)

    def test_retry_shows_the_model_what_was_wrong(self):
        llm = ScriptedLLM("Claro! Aqui está o pedido.", ok_answer(CALABRESA))
        result = extract(llm, VERSIONS["v2"], "uma calabresa")
        self.assertIsNotNone(result.order)
        self.assertEqual(result.attempts, 2)
        retry_messages = llm.calls[1]["messages"]
        self.assertEqual(retry_messages[1], {"role": "assistant", "content": "Claro! Aqui está o pedido."})
        self.assertIn("invalid JSON", retry_messages[2]["content"])

    def test_gives_up_after_two_attempts(self):
        bad = ok_answer({**CALABRESA, "flavors": ["bacon"]})
        result = extract(ScriptedLLM(bad, bad), VERSIONS["v2"], "uma de bacon")
        self.assertIsNone(result.order)
        self.assertEqual(result.attempts, 2)
        self.assertTrue(any("bacon" in p for p in result.problems))

    def test_refusal_is_not_retried(self):
        llm = ScriptedLLM(LLMError("the model declined to answer"))
        result = extract(llm, VERSIONS["v3"], "...")
        self.assertIsNone(result.order)
        self.assertEqual(len(llm.calls), 1)

    def test_customer_text_is_wrapped_in_tags(self):
        llm = ScriptedLLM(ok_answer(CALABRESA))
        extract(llm, VERSIONS["v3"], "uma calabresa")
        self.assertEqual(llm.calls[0]["messages"][0]["content"], "<message>uma calabresa</message>")

    def test_only_v3_sends_a_schema(self):
        for name, expected in (("v1", None), ("v2", None), ("v3", ORDER_SCHEMA)):
            llm = ScriptedLLM(ok_answer(CALABRESA))
            extract(llm, VERSIONS[name], "x")
            self.assertIs(llm.calls[0]["schema"], expected)


class ScoringTests(unittest.TestCase):
    case = Case("c", "msg", "ok", items=((("calabresa", "portuguesa"), "grande", 1), (("agua",), None, 2)))

    def extraction(self, *lines: Line, status: str = "ok") -> Extraction:
        return Extraction(order=Order(status, tuple(lines)), attempts=1)

    def test_order_of_lines_and_halves_does_not_matter(self):
        result = score(self.case, self.extraction(
            Line(("agua",), None, 2), Line(("portuguesa", "calabresa"), "grande", 1)))
        self.assertTrue(result.passed)

    def test_split_lines_count_as_merged(self):
        result = score(self.case, self.extraction(
            Line(("calabresa", "portuguesa"), "grande", 1), Line(("agua",), None, 1), Line(("agua",), None, 1)))
        self.assertTrue(result.passed)

    def test_wrong_quantity_or_size_fails(self):
        for lines in (
            (Line(("calabresa", "portuguesa"), "broto", 1), Line(("agua",), None, 2)),
            (Line(("calabresa", "portuguesa"), "grande", 1), Line(("agua",), None, 1)),
        ):
            with self.subTest(lines=lines):
                self.assertFalse(score(self.case, self.extraction(*lines)).passed)

    def test_notes_must_contain_the_keyword(self):
        case = Case("n", "msg", "ok", items=((("mussarela",), "grande", 1),), notes_contain=("tomate",))
        good = score(case, self.extraction(Line(("mussarela",), "grande", 1, "Sem tomate")))
        bad = score(case, self.extraction(Line(("mussarela",), "grande", 1, "")))
        self.assertTrue(good.passed)
        self.assertFalse(bad.notes_ok)

    def test_invalid_extraction_fails_everything(self):
        result = score(self.case, Extraction(order=None, attempts=2))
        self.assertFalse(result.status_ok or result.items_ok or result.passed)

    def test_report_with_a_fake_model(self):
        case = Case("simple", "uma calabresa grande", "ok", items=((("calabresa",), "grande", 1),))
        report = run_eval(ScriptedLLM(ok_answer(CALABRESA)), VERSIONS["v3"], [case])
        self.assertEqual(report.summary["pass"], "100%")
        self.assertEqual(report.summary["avg tokens"], 120)


class DatasetTests(unittest.TestCase):
    """DEVNOTE 04: the eval set and the prompt examples are data, so test them too."""

    def test_every_expected_answer_is_itself_a_valid_order(self):
        cases = load_cases()
        self.assertGreaterEqual(len(cases), 20)
        for case in cases:
            with self.subTest(case=case.id):
                items = [{"flavors": list(f), "size": s, "quantity": q, "notes": " ".join(case.notes_contain)}
                         for f, s, q in case.items]
                question = "?" if case.status == "needs_clarification" else None
                parse_order({"status": case.status, "items": items, "question": question})

    def test_case_ids_are_unique(self):
        ids = [c.id for c in load_cases()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_prompt_examples_are_valid_and_not_copied_from_the_eval(self):
        messages = {c.message for c in load_cases()}
        for message, answer in EXAMPLES:
            with self.subTest(example=message):
                parse_order(answer)
                self.assertNotIn(message, messages)

    def test_every_status_is_covered(self):
        statuses = {c.status for c in load_cases()}
        self.assertEqual(statuses, {"ok", "needs_clarification", "not_an_order"})

    def test_schema_enum_matches_the_menu(self):
        enum = ORDER_SCHEMA["properties"]["items"]["items"]["properties"]["flavors"]["items"]["enum"]
        self.assertEqual(set(enum), set(PIZZAS) | set(DRINKS))

    def test_menu_appears_in_v2_and_v3_but_not_v1(self):
        self.assertNotIn("frango_catupiry", VERSIONS["v1"].system)
        for name in ("v2", "v3"):
            self.assertIn("frango_catupiry", VERSIONS[name].system)


if __name__ == "__main__":
    unittest.main()


class AnthropicLLMTests(unittest.TestCase):
    """Checks the request we build, with a stand-in for the SDK client."""

    def make(self, stop_reason="end_turn", text='{"ok": 1}'):
        from types import SimpleNamespace as NS

        from prompt_lab.llm import AnthropicLLM

        sent: dict = {}

        def create(**kwargs):
            sent.update(kwargs)
            return NS(stop_reason=stop_reason, content=[NS(type="thinking"), NS(type="text", text=text)],
                      usage=NS(input_tokens=10, output_tokens=5))

        client = NS(beta=NS(messages=NS(create=create)))
        return AnthropicLLM(client=client), sent

    def test_request_shape(self):
        llm, sent = self.make()
        reply = llm.complete("system", [{"role": "user", "content": "x"}], ORDER_SCHEMA)
        self.assertEqual(reply, Reply('{"ok": 1}', 10, 5))
        self.assertEqual(sent["model"], "claude-opus-5-5")
        self.assertEqual(sent["output_config"]["effort"], "low")
        self.assertEqual(sent["output_config"]["format"], {"type": "json_schema", "schema": ORDER_SCHEMA})
        self.assertEqual(sent["fallbacks"], "default")

    def test_no_schema_means_no_format(self):
        llm, sent = self.make()
        llm.complete("system", [{"role": "user", "content": "x"}])
        self.assertNotIn("format", sent["output_config"])

    def test_refusal_and_cut_off_raise(self):
        for stop in ("refusal", "max_tokens"):
            llm, _ = self.make(stop_reason=stop)
            with self.subTest(stop), self.assertRaises(LLMError):
                llm.complete("s", [{"role": "user", "content": "x"}])
