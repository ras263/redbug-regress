"""Реестр REST-методов users.bugred.ru.

MagicSearch реализован полностью (реальные запросы + проверки).
Остальные документированные методы представлены заглушками: они не
выполняют сетевых вызовов и возвращают результат со статусом STUB.
"""

from .client import NetworkError

DOC_BASE = "https://testbase.atlassian.net/wiki/spaces/USERS/pages/"


class StubResult:
    status = "STUB"

    def __init__(self, method_name, http_method, path, doc_url, message):
        self.method_name = method_name
        self.http_method = http_method
        self.path = path
        self.doc_url = doc_url
        self.message = message


class StubMethod:
    """Заглушка REST-метода."""

    implemented = False

    def __init__(self, name, http_method, path, doc_url, description):
        self.name = name
        self.http_method = http_method
        self.path = path
        self.doc_url = doc_url
        self.description = description

    def execute(self, client, **params):
        return StubResult(
            method_name=self.name,
            http_method=self.http_method,
            path=self.path,
            doc_url=self.doc_url,
            message="Заглушка: метод %s не реализован в этом регресс-прогоне" % self.name,
        )


class DoRegisterMethod:
    """Полная реализация REST-метода POST /tasks/rest/doregister."""

    implemented = True
    name = "doRegister"
    http_method = "POST"
    path = "/tasks/rest/doregister"
    doc_url = DOC_BASE + "592674928/doRegister"
    description = "Регистрация пользователя"

    def register(self, client, email, name, password):
        return self._post(client, {
            "email": email,
            "name": name,
            "password": password,
        })

    def raw(self, client, payload):
        return self._post(client, payload)

    def _post(self, client, payload):
        try:
            return client.post_json(self.path, payload)
        except NetworkError:
            raise
        except ValueError:
            raise

    def execute(self, client, **params):
        return self.register(client, **params)


class MagicSearchMethod:
    """Полная реализация REST-метода POST /tasks/rest/magicsearch."""

    implemented = True
    name = "magicsearch"
    http_method = "POST"
    path = "/tasks/rest/magicsearch"
    doc_url = DOC_BASE + "1249378773/MagicSearch"
    description = "Поиск по сотрудникам и компаниям"

    def search(self, client, query, party_type=None, full_similarity=None,
               task_status=None, include=None, max_count=None):
        payload = {"query": query}
        if party_type is not None:
            payload["partyType"] = party_type
        if full_similarity is not None:
            payload["fullSimilarity"] = full_similarity
        if task_status is not None:
            payload["taskStatus"] = task_status
        if include is not None:
            payload["include"] = include
        if max_count is not None:
            payload["maxCount"] = max_count
        return self._post(client, payload)

    def raw(self, client, payload):
        return self._post(client, payload)

    def _post(self, client, payload):
        try:
            return client.post_json(self.path, payload)
        except NetworkError:
            raise
        except ValueError:
            raise

    def execute(self, client, **params):
        return self.search(client, **params)


METHODS = [
    MagicSearchMethod(),
    DoRegisterMethod(),
    StubMethod(
        "CreateCompany", "POST", "/tasks/rest/createcompany",
        DOC_BASE + "913014803/CreateCompany",
        "Создание компании",
    ),
    StubMethod(
        "CreateUser", "POST", "/tasks/rest/createuser",
        DOC_BASE + "871924071/CreateUser",
        "Создание пользователя с привязкой к компаниям и задачам",
    ),
    StubMethod(
        "CreateUserWithTasks", "POST", "/tasks/rest/createuserwithtasks",
        DOC_BASE + "896893349/CreateUserWithTasks",
        "Создание пользователя вместе с задачами",
    ),
    StubMethod(
        "AddAvatar", "POST", "/tasks/rest/addavatar",
        DOC_BASE + "994345363/AddAvatar",
        "Добавление аватара",
    ),
    StubMethod(
        "DeleteAvatar", "POST", "/tasks/rest/deleteavatar",
        DOC_BASE + "1027112964/DeleteAvatar",
        "Удаление аватара",
    ),
]


def get_methods():
    return list(METHODS)


def get_method(name):
    for method in METHODS:
        if method.name.lower() == name.lower():
            return method
    raise KeyError("Неизвестный метод: %s" % name)
