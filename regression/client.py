"""HTTP-клиент сервиса users.bugred.ru без внешних зависимостей."""

import json
import urllib.error
import urllib.request

BASE_URL = "https://users.bugred.ru"


class NetworkError(Exception):
    """Сетевая ошибка при обращении к сервису."""


class ApiResponse:
    """Ответ REST API: HTTP-статус, тело и заголовки."""

    def __init__(self, status_code, body_bytes, headers=None):
        self.status_code = status_code
        self.body_bytes = body_bytes
        self.headers = headers or {}

    @property
    def text(self):
        return self.body_bytes.decode("utf-8", errors="replace")

    def json(self):
        try:
            return json.loads(self.text)
        except ValueError as exc:
            raise ValueError(
                "Ответ не является JSON (HTTP %s): %r"
                % (self.status_code, self.text[:200])
            ) from exc

    def __repr__(self):
        return "ApiResponse(status_code=%r, body_bytes=%d)" % (
            self.status_code,
            len(self.body_bytes),
        )


class Client:
    """Тонкая обёртка над REST API users.bugred.ru."""

    def __init__(self, base_url=BASE_URL, timeout=30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def request(self, method, path, payload=None, headers=None):
        url = self.base_url + "/" + path.lstrip("/")
        data = None
        request_headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            request_headers["Content-Type"] = "application/json; charset=utf-8"
        if headers:
            request_headers.update(headers)

        req = urllib.request.Request(
            url, data=data, headers=request_headers, method=method.upper()
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return ApiResponse(resp.status, resp.read(), dict(resp.headers))
        except urllib.error.HTTPError as exc:
            return ApiResponse(exc.code, exc.read(), dict(exc.headers or {}))
        except urllib.error.URLError as exc:
            raise NetworkError("Не удалось обратиться к %s: %s" % (url, exc.reason)) from exc

    def post_json(self, path, payload):
        return self.request("POST", path, payload=payload)

    def get(self, path):
        return self.request("GET", path)
