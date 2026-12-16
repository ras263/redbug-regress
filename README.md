# Приложение регресс-тестирования users.bugred.ru

Набор проверок REST API учебного сервиса [users.bugred.ru](https://users.bugred.ru/) по документации [Users (Confluence)](https://testbase.atlassian.net/wiki/spaces/USERS/overview).

## Что реализовано

- **HTTP-клиент сервиса** (`regression/client.py`) — стандартная библиотека Python 3, без зависимостей.
- **Полностью реализованы и проверяются два REST-метода** — `POST /tasks/rest/magicsearch` (поиск по пользователям и компаниям) и `POST /tasks/rest/doregister` (регистрация пользователя).
- **Заглушки для остальных документированных методов** (`regression/methods.py`): `CreateCompany`, `CreateUser`, `CreateUserWithTasks`, `AddAvatar`, `DeleteAvatar`. Заглушки не делают сетевых вызовов и возвращают статус `STUB`.
- **Регресс-прогон с отчётами** — `main.py` печатает результат в консоль и сохраняет `reports/regression-report.json` и `reports/regression-report.md`.

## Проверки метода MagicSearch

Метод `POST /tasks/rest/magicsearch` (документация: [MagicSearch](https://testbase.atlassian.net/wiki/spaces/USERS/pages/1249378773/MagicSearch)):

| Проверка | Ожидание |
| --- | --- |
| Не передан `query` | HTTP 455, `code_error=455`, текст «Не найден обязательный параметр query» |
| Длина `query` > 1000 символов | HTTP 456, сообщение содержит «1000» |
| Недопустимый `partyType` | HTTP 457 |
| Недопустимый `taskStatus` | HTTP 458 |
| Недопустимый `include` | HTTP 459 |
| Поиск заведомо отсутствующего значения | HTTP 230, `foundCount=0`, `results=[]` |
| То же с `partyType=USER` | HTTP 230 |
| Поиск компании «Ромашка» (зависит от данных стенда, отключается `--skip-data`) | HTTP 234, есть компания с полями `name`, `id_company`, `why_block` |

## Проверки метода doRegister

Метод `POST /tasks/rest/doregister` (документация: [doRegister](https://testbase.atlassian.net/wiki/spaces/USERS/pages/592674928/doRegister)):

| Проверка | Ожидание |
| --- | --- |
| Не передан `email` | HTTP 200, `type=error`, сообщение содержит «email» |
| Не передан `name` | HTTP 200, `type=error`, сообщение содержит «name» |
| Не передан `password` | HTTP 200, `type=error`, сообщение содержит «password» |
| Регистрация нового пользователя (зависит от данных стенда, отключается `--skip-data`) | HTTP 200, есть поля `email`, `name`, `avatar`, `birthday`, `password`, переданный `email` совпадает |

Примечание: ошибки метода возвращаются с HTTP-кодом 200 и маркером `type:error` (в отличие от magicsearch, где используются коды 455–459). Проверки регистрации помечены как данные-зависимые: на стенде создаётся пользователь с уникальными email и ФИО, поэтому повторный прогон не конфликтует с уже созданными данными.

## Запуск

### Настройка локального окружения

Приложение использует только стандартную библиотеку Python — устанавливать внешние пакеты не нужно. Достаточно Python 3.9+ (проверено на 3.9 и 3.13; в `pyproject.toml` указан `requires-python >= 3.13`).

Сначала получите проект и перейдите в его папку (после клонирования из GitHub она называется `redbug-regress`):

```bash
git clone git@github.com:ras263/redbug-regress.git
cd redbug-regress
```

#### macOS

1. Проверьте Python: `python3 --version`. Если Python не установлен, установите его с [python.org](https://www.python.org/downloads/) или через Homebrew: `brew install python`.
2. Создайте и активируйте виртуальное окружение (рекомендуется, хотя приложение работает и без него):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Проверьте, что используется Python из окружения: `which python` и `python --version`.
4. Выход из окружения: `deactivate`.

#### Windows (PowerShell)

1. Проверьте Python: `py --version` (или `python --version`). Если Python не установлен, установите его с [python.org](https://www.python.org/downloads/), отметив при установке «Add python.exe to PATH».
2. Создайте и активируйте виртуальное окружение (рекомендуется):
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   Если PowerShell запрещает запуск скриптов, разрешите его для текущей сессии: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, либо используйте командную строку `cmd` и активацию `.venv\Scripts\activate.bat`.
3. Проверьте, что используется Python из окружения: `python --version` (в активированном окружении — версия 3.13).
4. Выход из окружения: `deactivate`.

#### Вариант с uv (macOS и Windows)

Если установлен [uv](https://docs.astral.sh/uv/getting-started/installation/), окружение и нужная версия Python создаются одной командой (команды одинаковы для macOS и Windows):

```bash
uv sync
uv run python main.py
```

`uv` создаст `.venv` по `pyproject.toml` и `uv.lock`; внешние зависимости не загружаются.

### Команды запуска

Команды выполняются из папки проекта (после клонирования — `redbug-regress`, при локальной разработке — `users-bugred-regression`).

**macOS / Linux (в активированном окружении):**

```bash
python3 main.py                  # полный прогон с реальными запросами к users.bugred.ru
python3 main.py --skip-data      # без проверки, зависящей от данных стенда
python3 main.py --report-dir reports
python3 -m unittest discover -s tests -v   # офлайн-тесты логики
```

**Windows (в активированном окружении PowerShell/cmd):**

```powershell
python main.py                   # полный прогон с реальными запросами к users.bugred.ru
python main.py --skip-data       # без проверки, зависящей от данных стенда
python main.py --report-dir reports
python -m unittest discover -s tests -v    # офлайн-тесты логики
```

Если виртуальное окружение не активировано и используется `uv`: `uv run python main.py` и `uv run python -m unittest discover -s tests -v`.

Код возврата: `0` — все проверки PASS, `1` — есть FAIL, `2` — ошибка запуска.

## Как реализовать проверку другого метода

Ниже — порядок замены заглушки на полноценную реализацию. Пример ниже — `doRegister`, уже реализованный таким образом; по этой же схеме добавляются оставшиеся заглушки (`CreateCompany`, `CreateUser`, `CreateUserWithTasks`, `AddAvatar`, `DeleteAvatar`). Перед написанием проверок откройте страницу метода в документации и при необходимости один раз вызовите метод вручную (`curl`/Postman/Python-консоль), чтобы сверить фактический формат JSON-ответа.

1. **Опишите метод в `regression/methods.py`.** Создайте класс по образцу `MagicSearchMethod` и замените им соответствующую заглушку `StubMethod` в списке `METHODS`:

```python
class DoRegisterMethod:
    implemented = True
    name = "doRegister"
    http_method = "POST"
    path = "/tasks/rest/doregister"
    doc_url = DOC_BASE + "592674928/doRegister"
    description = "Регистрация пользователя"

    def register(self, client, email, name, password):
        return client.post_json(self.path, {
            "email": email,
            "name": name,
            "password": password,
        })

    def execute(self, client, **params):
        return self.register(client, **params)
```

   - `implemented = True` исключает метод из списка заглушек в отчёте.
   - Для GET-методов используйте `client.get(path)`, для POST — `client.post_json(path, payload)`.
   - Если метод меняет данные на стенде (создаёт пользователя/компанию), используйте уникальные значения (например, с временной меткой в email) и помните, что очистки данных в приложении нет.

2. **Добавьте проверки в `regression/checks.py`.** Опишите функцию `run_<name>_checks(client, method, skip_data=False)`, возвращающую список `CheckResult`. Используйте существующие помощники:
   - `_error_check(...)` — для проверки HTTP-статуса ошибки, `code_error` и текста `message`;
   - `_success_shape_check(...)` — для проверки кода 2xx и базовой структуры ответа;
   - `_pass(...)` / `_fail(...)` — для собственных assert'ов (например, проверки конкретных полей созданного пользователя).

```python
def run_doregister_checks(client, method, skip_data=False):
    results = []
    resp = method.register(client, "reg_<ts>@mail.com", "Рег <ts>", "1")
    if resp.status_code == 200:
        body = resp.json()
        if body.get("email") == "reg_<ts>@mail.com" and "password" in body:
            results.append(_pass("Регистрация нового пользователя", "email и password присутствуют"))
        else:
            results.append(_fail("Регистрация нового пользователя", "Нет ожидаемых полей", "email,password", list(body)))
    else:
        results.append(_fail("Регистрация нового пользователя", "Неожиданный HTTP-статус", 200, resp.status_code))
    return results
```

3. **Подключите проверки в `regression/runner.py`.** В `run_regression()` найдите реализованные методы (`m.implemented`) и вызовите для каждого свою функцию проверок, добавив результаты в общий список `checks`. Например:

```python
checks = []
for method in methods:
    if not method.implemented:
        continue
    if method.name == "magicsearch":
        checks += run_magicsearch_checks(client, method, skip_data=skip_data)
    elif method.name == "doRegister":
        checks += run_doregister_checks(client, method, skip_data=skip_data)
```

4. **Добавьте офлайн-тест в `tests/test_regression.py`.** Сделайте фейковый обработчик ответа по образцу `fake_magicsearch_handler` (или отдельный `FakeHttpClient`) и проверьте, что на корректном ответе все проверки PASS, а на неверном статусе/сообщении появляется FAIL. Запустите `python3 -m unittest discover -s tests -v`.

5. **Проверьте на реальном сервисе.** Запустите `python3 main.py`; убедитесь, что метод пропал из раздела «Заглушки», а его проверки появились в разделе проверок и в `reports/regression-report.json` / `.md`.

## Как проверить и отладить вручную в PyCharm

1. **Открыть проект:** `File → Open` → выберите папку `users-bugred-regression` (не родительскую). Убедитесь, что в `Settings → Project → Python Interpreter` выбран Python 3 (достаточно системного `python3`, внешние пакеты не нужны).
2. **Запустить приложение:** откройте `main.py`, правый клик → `Run 'main'`. Параметры запуска задаются в `Run → Edit Configurations → Parameters` (например, `--skip-data` или `--base-url https://users.bugred.ru`), `Working directory` должен быть папкой `users-bugred-regression`.
3. **Отладка (Debug):**
   - поставьте точку останова (клик слева от номера строки) в `regression/client.py` внутри `Client.request` — на строке с `urlopen` и на возврате `ApiResponse`;
   - в `regression/methods.py` — в `MagicSearchMethod._post`;
   - в `regression/checks.py` — в проверяемой функции (например, `_error_check` или `run_magicsearch_checks`);
   - запустите `main.py` через `Debug 'main'` (shift+F9) и просмотрите в окне Debugger значения `url`, `payload`, `request_headers`, после шага через `urlopen` — `resp.status_code`, `resp.text` (полный текст ответа) и `resp.json()`.
   - `Step Over` (F8) — выполнить строку, `Step Into` (F7) — войти в функцию, `Resume Program` — до следующей точки останова.
4. **Отладить один конкретный запрос без всего прогона:** создайте временный файл `debug_method.py` в корне проекта:

```python
from regression.client import Client
from regression.methods import MagicSearchMethod

client = Client()
method = MagicSearchMethod()
resp = method.search(client, "Ромашка")
print(resp.status_code)
print(resp.text)
```

   Поставьте точку останова на `print(resp.status_code)` или на строке `resp = ...` и запустите `debug_method.py` через `Debug`. Аналогично можно вызвать любой новый метод, например `DoRegisterMethod().register(client, ...)`.
5. **Отладка офлайн-тестов:** откройте `tests/test_regression.py`, правый клик по классу/файлу → `Debug 'Unittests in test_regression'` (или `Run` для обычного запуска). Точки останова работают и в тестах; сетевые запросы при этом не выполняются.
6. **Проверка результата вручную:** в окне `Run` сверьте итоговую строку `Итого: PASS=..., FAIL=..., STUB=...` и код возврата (0 — все проверки прошли, 1 — есть FAIL, 2 — ошибка запуска). Откройте `reports/regression-report.md` и проверьте, что реализованные проверки отображаются с ожидаемыми статусами.

## Ограничения

- Стенд общий и учебный: владелец может сбрасывать базу, поэтому данные-зависимые проверки (поиск «Ромашки», регистрация пользователя) помечены как данные-зависимые. Остальные проверки опираются на контракт статусов и текстов ошибок из документации.
- Реальные методы, кроме `magicsearch` и `doregister`, намеренно не вызываются — их поведение не проверяется.
