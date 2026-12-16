"""Офлайн-тесты приложения регресс-тестирования (без сетевых запросов)."""

import json
import unittest

from regression.checks import run_doregister_checks, run_magicsearch_checks
from regression.client import ApiResponse
from regression.methods import DoRegisterMethod, MagicSearchMethod, get_methods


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


def fake_doregister_handler(path, payload):
    if "email" not in payload:
        return make_response(200, {
            "type": "error",
            "message": "Параметр email является обязательным!",
        })
    if "name" not in payload:
        return make_response(200, {
            "type": "error",
            "message": "Параметр name является обязательным!",
        })
    if "password" not in payload:
        return make_response(200, {
            "type": "error",
            "message": "Параметр password является обязательным!",
        })
    return make_response(200, {
        "name": payload["name"],
        "avatar": "http://users.bugred.ru//tmp/default_avatar.jpg",
        "password": "4dff4ea340f0a823f15d3f4f01ab62eae0e5da579ccb851f8d",
        "birthday": 0,
        "email": payload["email"],
        "gender": "",
        "date_start": 0,
        "hobby": "",
    })


class MethodRegistryTest(unittest.TestCase):
    def test_magicsearch_implemented_and_others_stubbed(self):
        methods = get_methods()
        implemented = [m for m in methods if m.implemented]
        stubs = [m for m in methods if not m.implemented]
        self.assertEqual(sorted(m.name for m in implemented),
                         ["doRegister", "magicsearch"])
        self.assertEqual(
            sorted(m.name for m in stubs),
            sorted([
                "CreateCompany", "CreateUser",
                "CreateUserWithTasks", "AddAvatar", "DeleteAvatar",
            ]),
        )

    def test_stub_does_not_call_network(self):
        handlers_called = []
        client = FakeHttpClient(lambda path, payload: handlers_called.append(path) or make_response(200, {}))
        stub = next(m for m in get_methods() if m.name == "CreateCompany")
        result = stub.execute(client)
        self.assertEqual(result.status, "STUB")
        self.assertIn("CreateCompany", result.message)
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


class DoRegisterChecksTest(unittest.TestCase):
    def test_all_checks_pass_on_fake_api(self):
        client = FakeHttpClient(fake_doregister_handler)
        checks = run_doregister_checks(client, DoRegisterMethod())
        self.assertEqual(len(checks), 4)
        failed = [c.name for c in checks if c.status != "PASS"]
        self.assertEqual(failed, [])
        self.assertEqual(len(client.calls), 4)

    def test_missing_email_is_detected_as_fail(self):
        def handler(path, payload):
            if "email" not in payload:
                return make_response(200, {"type": "ok", "message": "не про ту ошибку"})
            return fake_doregister_handler(path, payload)

        client = FakeHttpClient(handler)
        checks = run_doregister_checks(client, DoRegisterMethod())
        failed = [c for c in checks if c.status == "FAIL"]
        self.assertTrue(any("email" in c.name for c in failed))

    def test_wrong_success_http_status_is_detected(self):
        def handler(path, payload):
            return make_response(500, {"name": "x"})

        client = FakeHttpClient(handler)
        checks = run_doregister_checks(client, DoRegisterMethod())
        failed = [c for c in checks if c.status == "FAIL"]
        self.assertTrue(any("Регистрация" in c.name for c in failed))

    def test_missing_success_field_is_detected(self):
        def handler(path, payload):
            return make_response(200, {
                "name": payload.get("name"),
                "email": payload.get("email"),
            })

        client = FakeHttpClient(handler)
        checks = run_doregister_checks(client, DoRegisterMethod())
        failed = [c for c in checks if c.status == "FAIL"]
        self.assertTrue(any("Регистрация" in c.name for c in failed))


if __name__ == "__main__":
    unittest.main()
