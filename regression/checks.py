"""Регрессионные проверки реализованных REST-методов."""

import datetime

from .client import NetworkError


class CheckResult:
    status = "PASS"

    def __init__(self, name, status, details="", expected=None, actual=None, data_dependent=False):
        self.name = name
        self.status = status
        self.details = details
        self.expected = expected
        self.actual = actual
        self.data_dependent = data_dependent

    def as_dict(self):
        return {
            "name": self.name,
            "status": self.status,
            "details": self.details,
            "expected": self.expected,
            "actual": self.actual,
            "data_dependent": self.data_dependent,
        }


def _fail(name, details, expected=None, actual=None, data_dependent=False):
    return CheckResult(name, "FAIL", details, expected, actual, data_dependent)


def _pass(name, details="", expected=None, actual=None, data_dependent=False):
    return CheckResult(name, "PASS", details, expected, actual, data_dependent)


def _error_check(method, client, name, payload, expected_code, expected_message=None,
                 expected_message_part=None):
    try:
        resp = method.raw(client, payload)
    except NetworkError as exc:
        return _fail(name, str(exc), expected_code, "NETWORK_ERROR")
    try:
        body = resp.json()
    except ValueError as exc:
        return _fail(name, str(exc), expected_code, resp.status_code)
    if resp.status_code != expected_code:
        return _fail(name, "Неверный HTTP-статус", expected_code, resp.status_code)
    body_code = body.get("code_error")
    if str(body_code) != str(expected_code):
        return _fail(
            name,
            "Неверный code_error в теле ответа",
            str(expected_code),
            body_code,
        )
    message = body.get("message")
    if not isinstance(message, str) or not message:
        return _fail(name, "Пустое поле message", "непустая строка", message)
    if expected_message is not None and message != expected_message:
        return _fail(name, "Неверный текст message", expected_message, message)
    if expected_message_part is not None and expected_message_part not in message:
        return _fail(
            name,
            "message не содержит ожидаемый фрагмент",
            expected_message_part,
            message,
        )
    return _pass(
        name,
        "HTTP %s, code_error=%s, message=%r" % (resp.status_code, body_code, message),
        expected_code,
        resp.status_code,
    )


def _success_shape_check(name, resp, expected_code, min_found=0):
    if resp.status_code != expected_code:
        return _fail(name, "Неверный HTTP-статус", expected_code, resp.status_code)
    try:
        body = resp.json()
    except ValueError as exc:
        return _fail(name, str(exc), expected_code, resp.status_code)
    if not isinstance(body, dict):
        return _fail(name, "Тело ответа не JSON-объект", "object", type(body).__name__)
    found = body.get("foundCount")
    results = body.get("results")
    if not isinstance(found, int) or isinstance(found, bool):
        return _fail(name, "foundCount не целое число", "int", found)
    if not isinstance(results, list):
        return _fail(name, "results не список", "list", type(results).__name__)
    if found < min_found:
        return _fail(name, "foundCount меньше ожидаемого", ">= %d" % min_found, found)
    if len(results) > max(found, 0) and found != 0:
        return _fail(name, "results содержит больше элементов, чем foundCount", found, len(results))
    for item in results:
        if not isinstance(item, dict):
            return _fail(name, "Элемент results не объект", "object", type(item).__name__)
        if item.get("type") not in ("user", "company"):
            return _fail(name, "Неверный тип результата", "user|company", item.get("type"))
    return _pass(
        name,
        "HTTP %s, foundCount=%s, results=%s" % (resp.status_code, found, len(results)),
        expected_code,
        resp.status_code,
    )


def _data_company_check(method, client, query):
    name = "Поиск существующей компании %r (данные-зависимая проверка)" % query
    try:
        resp = method.search(client, query)
    except NetworkError as exc:
        return _fail(name, str(exc), 234, "NETWORK_ERROR", data_dependent=True)
    if resp.status_code != 234:
        return _fail(
            name,
            "Ожидались найденные компании (возможно, данные на стенде изменены — "
            "запустите с --skip-data, чтобы исключить проверку)",
            234,
            resp.status_code,
            data_dependent=True,
        )
    try:
        body = resp.json()
    except ValueError as exc:
        return _fail(name, str(exc), 234, resp.status_code, data_dependent=True)
    results = body.get("results") or []
    companies = [r for r in results if r.get("type") == "company"]
    if not companies:
        return _fail(name, "В результатах нет компании", "company", "нет", data_dependent=True)
    company = companies[0]
    missing = [f for f in ("name", "id_company", "why_block") if f not in company]
    if missing:
        return _fail(name, "Нет обязательных полей компании: %s" % ", ".join(missing),
                     "name,id_company,why_block", sorted(company.keys()), data_dependent=True)
    if not isinstance(company.get("id_company"), int):
        return _fail(name, "id_company не число", "int", company.get("id_company"),
                     data_dependent=True)
    return _pass(
        name,
        "HTTP 234, найдено компаний=%d, первая: id_company=%s, name=%r"
        % (len(companies), company.get("id_company"), company.get("name")),
        234,
        resp.status_code,
        data_dependent=True,
    )


def run_magicsearch_checks(client, method, skip_data=False):
    """Выполняет набор проверок метода MagicSearch и возвращает список CheckResult."""
    results = []

    results.append(
        _error_check(
            method, client,
            "Ошибка 455: не передан обязательный query",
            {},
            455,
            expected_message="Не найден обязательный параметр query",
        )
    )
    results.append(
        _error_check(
            method, client,
            "Ошибка 456: длина query больше 1000 символов",
            {"query": "a" * 1001},
            456,
            expected_message_part="1000",
        )
    )
    results.append(
        _error_check(
            method, client,
            "Ошибка 457: недопустимый partyType",
            {"query": "x", "partyType": "BAD"},
            457,
        )
    )
    results.append(
        _error_check(
            method, client,
            "Ошибка 458: недопустимый taskStatus",
            {"query": "x", "taskStatus": "BAD"},
            458,
        )
    )
    results.append(
        _error_check(
            method, client,
            "Ошибка 459: недопустимый include",
            {"query": "x", "include": ["BAD"]},
            459,
        )
    )

    try:
        resp = method.search(client, "zzz_no_such_company_qqq_zzz")
        results.append(
            _success_shape_check(
                "Пустой поиск: неизвестный запрос возвращает 230 и пустой results",
                resp, 230, min_found=0,
            )
        )
        if resp.status_code == 230:
            try:
                body = resp.json()
                if body.get("foundCount") != 0 or body.get("results") != []:
                    results.append(
                        _fail(
                            "Пустой поиск: foundCount=0 и results=[]",
                            "Пустой ответ имеет неожиданное содержимое",
                            {"foundCount": 0, "results": []},
                            {"foundCount": body.get("foundCount"),
                             "results": body.get("results")},
                        )
                    )
                else:
                    results.append(
                        _pass("Пустой поиск: foundCount=0 и results=[]", "Ответ пустой")
                    )
            except ValueError as exc:
                results.append(_fail("Пустой поиск: foundCount=0 и results=[]", str(exc)))
    except NetworkError as exc:
        results.append(_fail("Пустой поиск", str(exc), 230, "NETWORK_ERROR"))

    try:
        resp = method.search(client, "zzz_no_such_company_qqq_zzz", party_type="USER")
        results.append(
            _success_shape_check(
                "Фильтр partyType=USER на неизвестном запросе возвращает 230",
                resp, 230, min_found=0,
            )
        )
    except NetworkError as exc:
        results.append(
            _fail("Фильтр partyType=USER на неизвестном запросе", str(exc), 230, "NETWORK_ERROR")
        )

    if not skip_data:
        results.append(
            _data_company_check(method, client, "Ромашка")
        )

    return results


def _register_error_check(method, client, name, payload, expected_text_part):
    """Проверяет отсутствие обязательного параметра: HTTP 200 и type=error.

    Метод doRegister возвращает ошибки с HTTP-кодом 200 и маркером
    {"type": "error", "message": ...}, в отличие от magicsearch (коды 4xx).
    """
    try:
        resp = method.raw(client, payload)
    except NetworkError as exc:
        return _fail(name, str(exc), expected_text_part, "NETWORK_ERROR")
    if resp.status_code != 200:
        return _fail(name, "Неверный HTTP-статус", 200, resp.status_code)
    try:
        body = resp.json()
    except ValueError as exc:
        return _fail(name, str(exc), 200, resp.status_code)
    expected_type = "error"
    actual_type = body.get("type")
    if actual_type != expected_type:
        return _fail(name, "Неверный type ответа", expected_type, actual_type)
    message = body.get("message")
    if not isinstance(message, str) or not message:
        return _fail(name, "Пустое поле message", "непустая строка", message)
    if expected_text_part not in message:
        return _fail(
            name,
            "message не содержит ожидаемый фрагмент",
            expected_text_part,
            message,
        )
    return _pass(
        name,
        "HTTP %s, type=error, message содержит %r" % (resp.status_code, expected_text_part),
        200,
        resp.status_code,
    )


def run_doregister_checks(client, method, skip_data=False):
    """Выполняет набор проверок метода doRegister и возвращает список CheckResult.

    Регистрация создаёт данные на общем стенде (пользователя с уникальными
    email и ФИО), поэтому все проверки помечены как данные-зависимые:
    повторный прогон использует новые уникальные email/имя и не конфликтует
    с уже созданными пользователями.
    """
    results = []
    ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f")
    unique_email = "reg_%d@mail.com" % int(datetime.datetime.now().timestamp() * 1000)
    unique_name = "Рег %s" % ts
    password = "1"

    results.append(
        _register_error_check(
            method, client,
            "doRegister: без email возвращает ошибку",
            {"name": unique_name, "password": password},
            "email",
        )
    )
    results.append(
        _register_error_check(
            method, client,
            "doRegister: без name возвращает ошибку",
            {"email": unique_email, "password": password},
            "name",
        )
    )
    results.append(
        _register_error_check(
            method, client,
            "doRegister: без password возвращает ошибку",
            {"email": unique_email, "name": unique_name},
            "password",
        )
    )

    data_check_name = "Регистрация нового пользователя (данные-зависимая проверка)"
    try:
        reg_result = method.register(client, unique_email, unique_name, password)
    except NetworkError as exc:
        results.append(
            _fail(data_check_name, str(exc), 200, "NETWORK_ERROR", data_dependent=True)
        )
        return results
    if reg_result.status_code != 200:
        results.append(
            _fail(data_check_name, "Неверный HTTP-статус", 200, reg_result.status_code,
                  data_dependent=True)
        )
        return results
    try:
        body = reg_result.json()
    except ValueError as exc:
        results.append(
            _fail(data_check_name, str(exc), 200, reg_result.status_code, data_dependent=True)
        )
        return results
    if not isinstance(body, dict):
        results.append(
            _fail(data_check_name, "Тело ответа не JSON-объект", "object",
                  type(body).__name__, data_dependent=True)
        )
        return results
    required = ("email", "name", "avatar", "birthday", "password")
    missing = [f for f in required if f not in body]
    if missing:
        results.append(
            _fail(data_check_name,
                  "Нет обязательных полей ответа: %s" % ", ".join(missing),
                  ",".join(required), ",".join(sorted(body.keys())), data_dependent=True)
        )
        return results
    if body.get("email") != unique_email:
        results.append(
            _fail(data_check_name, "email ответа не совпадает с отправленным",
                  unique_email, body.get("email"), data_dependent=True)
        )
        return results
    if not isinstance(body.get("birthday"), int):
        results.append(
            _fail(data_check_name, "birthday не число", "int", body.get("birthday"),
                  data_dependent=True)
        )
        return results
    results.append(
        _pass(data_check_name,
              "HTTP 200, email=%s, name=%r" % (unique_email, unique_name),
              200, reg_result.status_code, data_dependent=True)
    )
    return results
