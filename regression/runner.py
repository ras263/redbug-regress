"""Запуск регресс-прогона и формирование отчёта."""

import datetime
import json
import os

from .checks import run_doregister_checks, run_magicsearch_checks
from .client import BASE_URL, Client, NetworkError
from .methods import get_methods


class StubEntry:
    status = "STUB"

    def __init__(self, method, message):
        self.name = method.name
        self.http_method = method.http_method
        self.path = method.path
        self.doc_url = method.doc_url
        self.description = method.description
        self.message = message

    def as_dict(self):
        return {
            "name": self.name,
            "http_method": self.http_method,
            "path": self.path,
            "doc_url": self.doc_url,
            "description": self.description,
            "status": self.status,
            "message": self.message,
        }


def run_regression(base_url=BASE_URL, skip_data=False, timeout=30):
    client = Client(base_url=base_url, timeout=timeout)
    methods = get_methods()
    magicsearch = next(m for m in methods if m.name == "magicsearch")
    doregister = next(m for m in methods if m.name == "doRegister")

    checks = run_magicsearch_checks(client, magicsearch, skip_data=skip_data)
    checks += run_doregister_checks(client, doregister, skip_data=skip_data)
    stubs = []
    implemented = []
    for method in methods:
        if method.implemented:
            implemented.append(method)
            continue
        result = method.execute(client)
        stubs.append(StubEntry(method, result.message))

    passed = sum(1 for c in checks if c.status == "PASS")
    failed = sum(1 for c in checks if c.status == "FAIL")
    return {
        "service": "users.bugred.ru",
        "base_url": base_url,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "implemented_methods": [
            {
                "name": m.name,
                "http_method": m.http_method,
                "path": m.path,
                "doc_url": m.doc_url,
                "description": m.description,
            }
            for m in implemented
        ],
        "summary": {
            "passed": passed,
            "failed": failed,
            "stubs": len(stubs),
            "total_checks": len(checks),
        },
        "checks": [c.as_dict() for c in checks],
        "stubs": [s.as_dict() for s in stubs],
    }


def render_text(report):
    lines = []
    lines.append("Регресс-тест users.bugred.ru")
    lines.append("Сервис: %s" % report["base_url"])
    for impl in report["implemented_methods"]:
        lines.append("Реализованный метод: %s %s (%s)"
                     % (impl["http_method"], impl["path"], impl["name"]))
    lines.append("")
    lines.append("Проверки:")
    for check in report["checks"]:
        lines.append("  [%s] %s — %s" % (check["status"], check["name"], check["details"]))
    lines.append("")
    lines.append("Заглушки остальных методов:")
    for stub in report["stubs"]:
        lines.append(
            "  [STUB] %s %s (%s) — %s"
            % (stub["http_method"], stub["path"], stub["name"], stub["description"])
        )
    lines.append("")
    summary = report["summary"]
    lines.append(
        "Итого: PASS=%d, FAIL=%d, STUB=%d"
        % (summary["passed"], summary["failed"], summary["stubs"])
    )
    return "\n".join(lines)


def render_markdown(report):
    lines = [
        "# Отчёт о регресс-тесте users.bugred.ru",
        "",
        "- Дата: %s" % report["generated_at"],
        "- Сервис: %s" % report["base_url"],
        "",
    ]
    for impl in report["implemented_methods"]:
        lines.append("- Реализованный метод: `%s %s` (%s), документация: %s"
                     % (impl["http_method"], impl["path"], impl["name"], impl["doc_url"]))
    lines += [
        "",
        "## Проверки",
        "",
        "| Статус | Проверка | Детали | Ожидалось | Факт |",
        "| --- | --- | --- | --- | --- |",
    ]
    for check in report["checks"]:
        lines.append(
            "| %s | %s | %s | %s | %s |"
            % (
                check["status"],
                str(check["name"]).replace("|", "\\|"),
                str(check["details"]).replace("|", "\\|"),
                str(check["expected"]),
                str(check["actual"]),
            )
        )
    lines += [
        "",
        "## Заглушки остальных методов",
        "",
        "| Метод | HTTP | Путь | Описание | Статус |",
        "| --- | --- | --- | --- | --- |",
    ]
    for stub in report["stubs"]:
        lines.append(
            "| %s | %s | %s | %s | STUB |"
            % (stub["name"], stub["http_method"], stub["path"], stub["description"])
        )
    summary = report["summary"]
    lines += [
        "",
        "## Итого",
        "",
        "PASS: %d, FAIL: %d, STUB: %d"
        % (summary["passed"], summary["failed"], summary["stubs"]),
        "",
    ]
    return "\n".join(lines)


def write_reports(report, report_dir):
    os.makedirs(report_dir, exist_ok=True)
    json_path = os.path.join(report_dir, "regression-report.json")
    md_path = os.path.join(report_dir, "regression-report.md")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(render_markdown(report))
    return json_path, md_path
