#!/usr/bin/env python3
"""CLI приложения регресс-тестирования REST API users.bugred.ru."""

import argparse
import os
import sys

from regression.client import BASE_URL
from regression.runner import render_text, run_regression, write_reports


def build_parser():
    parser = argparse.ArgumentParser(
        description="Регресс-тест REST API users.bugred.ru (реализован magicsearch, остальные методы — заглушки)"
    )
    parser.add_argument("--base-url", default=os.environ.get("USERS_BOGRED_BASE_URL", BASE_URL),
                        help="Базовый URL сервиса (по умолчанию %s)" % BASE_URL)
    parser.add_argument("--timeout", type=int, default=30, help="Таймаут HTTP-запроса в секундах")
    parser.add_argument("--skip-data", action="store_true",
                        help="Пропустить проверку, зависящую от данных стенда (поиск компании «Ромашка»)")
    parser.add_argument("--report-dir", default="reports",
                        help="Каталог для отчётов regression-report.json и regression-report.md")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = run_regression(base_url=args.base_url, skip_data=args.skip_data, timeout=args.timeout)
    except Exception as exc:  # noqa: BLE001 — верхнеуровневый перехват для CLI
        print("Ошибка запуска регресс-теста: %s" % exc, file=sys.stderr)
        return 2

    print(render_text(report))
    json_path, md_path = write_reports(report, args.report_dir)
    print("\nОтчёты: %s, %s" % (os.path.abspath(json_path), os.path.abspath(md_path)))

    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
