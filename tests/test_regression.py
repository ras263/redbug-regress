"""Офлайн-тесты приложения регресс-тестирования (без сетевых запросов)."""

import json
import unittest

from regression.checks import run_magicsearch_checks
from regression.client import ApiResponse
from regression.methods import MagicSearchMethod, get_methods


class FakeHttpClient:
    """Подменяет HTTP-транспорт, возвращая заранее заданные ответы."""

    def __init__(self, handler):
        self.handler = handler
        self.calls = []

    def post_json(self, path, payload):
        self.calls.append((path, payload))
        return self.handler(path, payload)


def make_response(status_code, body):
    return ApiResponse(status_code, json.dumps(body, ensure_ascii=False).encode("utf-8"))


def fake_magicsearch_handler(path, payload):
    if "query" not in payload:
        status, body = 455, {
            "code_error": "455",
            "message": "Не найден обязательный параметр query",
        }
    elif len(payload["query"]) > 1000:
        status, body = 456, {
            "code_error": "456",
            "message": "Длина запроса не должна превышать 1000 символов",
        }
    elif payload.get("partyType") == "BAD":
        status, body = 457, {
            "code_error": "457",
            "message": "Параметр partyType может принимать только значения: ALL,USER, COMPANY",
        }
    elif payload.get("taskStatus") == "BAD":
        status, body = 458, {
            "code_error": "458",
            "message": "Параметр taskStatus может принимать только значения: ALL, ACTUAL, COMPLETE, FAIL",
        }
    elif payload.get("include") == ["BAD"]:
        status, body = 459, {
            "code_error": "459",
            "message": "Параметр include может принимать только значения: ALL, USER, COMPANY, TASK, WHY",
        }
    elif payload.get("query") == "Ромашка":
        status, body = 234, {
            "foundCount": 1,
            "results": [{
                "name": "Ромашка",
                "type": "company",
                "inn": "1234567890",
                "id_company": 7,
                "why_block": [{"field": "name", "value": "Ромашка"}],
            }],
        }
    else:
        status, body = 230, {"foundCount": 0, "results": []}
    return make_response(status, body)


class MethodRegistryTest(unittest.TestCase):
    def test_magicsearch_implemented_and_others_stubbed(self):
        methods = get_methods()
        implemented = [m for m in methods if m.implemented]
        stubs = [m for m in methods if not m.implemented]
        self.assertEqual([m.name for m in implemented], ["magicsearch"])
        self.assertEqual(
            sorted(m.name for m in stubs),
            sorted([
                "doRegister", "CreateCompany", "CreateUser",
                "CreateUserWithTasks", "AddAvatar", "DeleteAvatar",
            ]),
        )

    def test_stub_does_not_call_network(self):
        handlers_called = []
        client = FakeHttpClient(lambda path, payload: handlers_called.append(path) or make_response(200, {}))
        stub = next(m for m in get_methods() if m.name == "doRegister")
        result = stub.execute(client)
        self.assertEqual(result.status, "STUB")
        self.assertIn("doRegister", result.message)
        self.assertEqual(handlers_called, [])


class MagicSearchChecksTest(unittest.TestCase):
    def test_all_checks_pass_on_fake_api(self):
        client = FakeHttpClient(fake_magicsearch_handler)
        checks = run_magicsearch_checks(client, MagicSearchMethod())
        self.assertEqual(len(checks), 9)
        failed = [c.name for c in checks if c.status != "PASS"]
        self.assertEqual(failed, [])
        self.assertEqual(len(client.calls), 8)

    def test_error_check_detects_wrong_status(self):
        def handler(path, payload):
            if "query" not in payload:
                return make_response(200, {"code_error": "455", "message": "x"})
            return fake_magicsearch_handler(path, payload)

        client = FakeHttpClient(handler)
        checks = run_magicsearch_checks(client, MagicSearchMethod(), skip_data=True)
        failed = [c for c in checks if c.status == "FAIL"]
        self.assertTrue(any("455" in c.name for c in failed))

    def test_error_check_detects_wrong_message(self):
        def handler(path, payload):
            if "query" not in payload:
                return make_response(455, {"code_error": "455", "message": "неверный текст"})
            return fake_magicsearch_handler(path, payload)

        client = FakeHttpClient(handler)
        checks = run_magicsearch_checks(client, MagicSearchMethod(), skip_data=True)
        failed = [c for c in checks if c.status == "FAIL"]
        self.assertTrue(any("455" in c.name for c in failed))

    def test_data_check_can_be_skipped(self):
        client = FakeHttpClient(lambda path, payload: make_response(230, {"foundCount": 0, "results": []}))
        checks = run_magicsearch_checks(client, MagicSearchMethod(), skip_data=True)
        self.assertTrue(all(not c.data_dependent for c in checks))
        checks_with_data = run_magicsearch_checks(client, MagicSearchMethod(), skip_data=False)
        self.assertTrue(any(c.data_dependent for c in checks_with_data))


if __name__ == "__main__":
    unittest.main()
